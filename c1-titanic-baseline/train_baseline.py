from pathlib import Path
import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).parent / "data"
OUT_PATH = Path(__file__).parent / "submission.csv"


def extract_title(names: pd.Series) -> pd.Series:
    titles = names.str.extract(r",\s*([^\.]+)\.", expand=False).str.strip()
    mapping = {
        "Mlle": "Miss",
        "Ms": "Miss",
        "Mme": "Mrs",
        "Lady": "Rare",
        "Countess": "Rare",
        "Capt": "Rare",
        "Col": "Rare",
        "Don": "Rare",
        "Dr": "Rare",
        "Major": "Rare",
        "Rev": "Rare",
        "Sir": "Rare",
        "Jonkheer": "Rare",
        "Dona": "Rare",
    }
    titles = titles.replace(mapping)
    return titles.where(titles.isin(["Mr", "Miss", "Mrs", "Master"]), "Rare")


def build_features(
    train_df: pd.DataFrame, test_df: pd.DataFrame
) -> tuple[np.ndarray, np.ndarray]:
    tr = train_df.copy()
    te = test_df.copy()

    age_med = tr["Age"].median()
    fare_med = tr["Fare"].median()
    emb_mode = tr["Embarked"].mode().iloc[0]

    frames = []
    for df in (tr, te):
        age_missing = df["Age"].isna().astype(float)
        age = df["Age"].fillna(age_med)
        fare = np.log1p(df["Fare"].fillna(fare_med).clip(lower=0))
        emb = df["Embarked"].fillna(emb_mode)
        title = extract_title(df["Name"])
        fam_size = df["SibSp"] + df["Parch"] + 1
        is_alone = (fam_size == 1).astype(float)

        feat = pd.DataFrame(
            {
                "sex": (df["Sex"] == "female").astype(float),
                "pclass_1": (df["Pclass"] == 1).astype(float),
                "pclass_2": (df["Pclass"] == 2).astype(float),
                "age": age,
                "age_missing": age_missing,
                "fare": fare,
                "sibsp": df["SibSp"].astype(float),
                "parch": df["Parch"].astype(float),
                "fam_size": fam_size.astype(float),
                "is_alone": is_alone,
                "emb_C": (emb == "C").astype(float),
                "emb_Q": (emb == "Q").astype(float),
                "title_Miss": (title == "Miss").astype(float),
                "title_Mrs": (title == "Mrs").astype(float),
                "title_Master": (title == "Master").astype(float),
                "title_Rare": (title == "Rare").astype(float),
            }
        )
        frames.append(feat.to_numpy(dtype=np.float64))

    X_tr, X_te = frames
    cont_idx = [3, 5, 6, 7, 8]
    mean = X_tr[:, cont_idx].mean(axis=0)
    std = X_tr[:, cont_idx].std(axis=0)
    std[std == 0] = 1.0
    X_tr[:, cont_idx] = (X_tr[:, cont_idx] - mean) / std
    X_te[:, cont_idx] = (X_te[:, cont_idx] - mean) / std
    return X_tr, X_te


def sigmoid(z: np.ndarray) -> np.ndarray:
    z = np.clip(z, -30.0, 30.0)
    return 1.0 / (1.0 + np.exp(-z))


def fit_logreg_irls(
    X: np.ndarray, y: np.ndarray, l2: float = 1.0, max_iter: int = 25
) -> np.ndarray:
    Xb = np.column_stack([np.ones(len(X)), X])
    w = np.zeros(Xb.shape[1], dtype=np.float64)
    reg = np.eye(Xb.shape[1]) * l2
    reg[0, 0] = 0.0
    for _ in range(max_iter):
        p = sigmoid(Xb @ w)
        W = np.clip(p * (1.0 - p), 1e-6, None)
        H = (Xb.T * W) @ Xb + reg
        g = Xb.T @ (p - y) + reg @ w
        step = np.linalg.solve(H, g)
        w -= step
        if np.max(np.abs(step)) < 1e-6:
            break
    return w


def predict_proba(X: np.ndarray, w: np.ndarray) -> np.ndarray:
    Xb = np.column_stack([np.ones(len(X)), X])
    return sigmoid(Xb @ w)


def stratified_kfold_indices(
    y: np.ndarray, n_splits: int = 5, seed: int = 42
) -> list[tuple[np.ndarray, np.ndarray]]:
    rng = np.random.default_rng(seed)
    folds = [[] for _ in range(n_splits)]
    for cls in np.unique(y):
        idx = np.where(y == cls)[0]
        rng.shuffle(idx)
        for i, split in enumerate(np.array_split(idx, n_splits)):
            folds[i].extend(split.tolist())
    all_idx = np.arange(len(y))
    result = []
    for i in range(n_splits):
        val_idx = np.array(sorted(folds[i]), dtype=int)
        tr_idx = np.setdiff1d(all_idx, val_idx, assume_unique=True)
        result.append((tr_idx, val_idx))
    return result


def main() -> None:
    train_df = pd.read_csv(DATA_DIR / "train.csv")
    test_df = pd.read_csv(DATA_DIR / "test.csv")
    sample_sub = pd.read_csv(DATA_DIR / "gender_submission.csv")

    y = train_df["Survived"].to_numpy(dtype=np.float64)
    folds = stratified_kfold_indices(y, n_splits=5, seed=42)

    oof_preds = np.zeros(len(train_df), dtype=np.float64)
    test_probs = np.zeros(len(test_df), dtype=np.float64)
    fold_accs = []

    for fold_id, (tr_idx, val_idx) in enumerate(folds, start=1):
        X_tr, X_val = build_features(train_df.iloc[tr_idx], train_df.iloc[val_idx])
        _, X_te = build_features(train_df.iloc[tr_idx], test_df)
        w = fit_logreg_irls(X_tr, y[tr_idx], l2=2.0)
        val_p = predict_proba(X_val, w)
        oof_preds[val_idx] = val_p
        acc = float(((val_p >= 0.5).astype(int) == y[val_idx].astype(int)).mean())
        fold_accs.append(acc)
        test_probs += predict_proba(X_te, w) / len(folds)
        print(f"Fold {fold_id} accuracy: {acc:.4f}")

    oof_acc = float(((oof_preds >= 0.5).astype(int) == y.astype(int)).mean())
    print(f"OOF 5-fold accuracy: {oof_acc:.4f} (mean={np.mean(fold_accs):.4f})")

    sub = pd.DataFrame(
        {
            "PassengerId": test_df["PassengerId"].astype(int),
            "Survived": (test_probs >= 0.5).astype(int),
        }
    )

    assert list(sub.columns) == list(sample_sub.columns), "Column mismatch"
    assert len(sub) == len(sample_sub), f"Row count mismatch: {len(sub)}"
    assert (sub["PassengerId"].values == sample_sub["PassengerId"].values).all(), "PassengerId order mismatch"
    assert not sub.isna().any().any(), "Null values found"
    assert set(sub["Survived"].unique()).issubset({0, 1}), "Invalid Survived values"

    sub.to_csv(OUT_PATH, index=False)
    print(f"Saved {OUT_PATH} ({len(sub)} rows, survived={int(sub['Survived'].sum())})")


if __name__ == "__main__":
    main()
