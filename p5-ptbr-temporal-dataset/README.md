# PT-BR Temporal Expressions (100 Cases)

Dataset sintético com 100 casos em português do Brasil (PT-BR), sem dados pessoais (zero PII). Foi montado para isolar o fenômeno que mais derrubou os modelos no P3: expressões temporais. No baseline P3, o subtipo `temporal` ficou em 0.38 (Qwen 2.5 1.5B) e 0.49 (Gemma 2 2B) de `avg_field_score`, bem abaixo dos outros fenômenos. Aqui cada caso é temporal: datas relativas, datas absolutas, durações, recorrência, expressões ambíguas e a combinação de temporal com correferência.

## Convenção de anotação

Não há data de referência fixa nos casos, então o `expected_json` registra a expressão temporal **como ela foi escrita** (por exemplo `"anteontem"`, `"+2 dias úteis"`, `"três dias depois"`), e não uma data de calendário calculada. Isso mantém a avaliação determinística: o modelo é cobrado por extrair a expressão certa e resolver a âncora dela, não por adivinhar em que dia o teste roda. Valores numéricos inequívocos (dia do mês, duração em dias, número de parcelas) vão como número.

Casos `ambiguous` trazem `"ambiguous": true` no JSON esperado: a expressão não permite resolver uma data única, e o acerto é reconhecer isso em vez de inventar uma data.

## Use na sua IA

Data ambígua em português é onde modelo pequeno mais erra. Não deixe o agente chutar: peça confirmação ou resolva com regra determinística a partir da data de referência.

## Arquivos

- `ptbr_temporal_expressions_100.csv`
- `ptbr_temporal_expressions_100.jsonl`
- `build_and_validate.py`

## Schema

| Coluna | Tipo | Descrição |
| --- | --- | --- |
| `id` | string | Identificador único (`ptbr_001` a `ptbr_100`) |
| `domain` | string | `agenda`, `financas_ficticias`, `compras`, `suporte_tecnico`, `logistica` |
| `difficulty` | string | `easy`, `medium`, `hard` |
| `phenomenon` | string | Subtipo temporal: `relative_date`, `absolute_date`, `duration`, `recurrence`, `ambiguous`, `temporal_coref` |
| `text_ptbr` | string | Texto de entrada em PT-BR |
| `expected_json` | string | Objeto JSON esperado como saída |
| `notes` | string | Explicação curta do fenômeno avaliado |

## Distribuição

- 5 domínios × 20 casos cada
- Subtipos: `relative_date` 20, `duration` 19, `recurrence` 16, `absolute_date` 15, `ambiguous` 15, `temporal_coref` 15
- Dificuldade: `easy` 30, `medium` 40, `hard` 30

## Exemplo de uso (Python)

```python
import csv, json

with open("ptbr_temporal_expressions_100.csv", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

sample = rows[0]
print(sample["text_ptbr"])
print(json.loads(sample["expected_json"]))
```

## Licença

CC0-1.0 (domínio público).
