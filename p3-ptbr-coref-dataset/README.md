# PT-BR Coreference & Structured Extraction (100 Cases)

Dataset sintético com 100 casos em Português do Brasil (PT-BR), sem dados pessoais (zero PII), para avaliação de extração estruturada em JSON com foco em correferência, inversão de papéis, negação, referências temporais e múltiplas entidades.

## Arquivos

- `ptbr_coref_extraction_100.csv`
- `ptbr_coref_extraction_100.jsonl`
- `build_and_validate.py`

## Schema

| Coluna | Tipo | Descrição |
| --- | --- | --- |
| `id` | string | Identificador único (`ptbr_001` a `ptbr_100`) |
| `domain` | string | `agenda`, `financas_ficticias`, `compras`, `suporte_tecnico`, `logistica` |
| `difficulty` | string | `easy`, `medium`, `hard` |
| `phenomenon` | string | `coreference`, `negation`, `entity_swap`, `temporal`, `multi_entity` |
| `text_ptbr` | string | Texto de entrada em PT-BR |
| `expected_json` | string | Objeto JSON esperado como saída |
| `notes` | string | Explicação curta do fenômeno avaliado |

## Exemplo de Uso (Python)

```python
import csv, json

with open("ptbr_coref_extraction_100.csv", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

sample = rows[0]
print(sample["text_ptbr"])
print(json.loads(sample["expected_json"]))
```

## Licença

CC0-1.0 (Domínio Público).
