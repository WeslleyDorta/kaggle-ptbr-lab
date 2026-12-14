# PT-BR Ambiguous Temporal Expressions (100 Cases)

Dataset sintético com 100 casos em português do Brasil (PT-BR), sem dados pessoais (zero PII). Foi montado para investigar o fenômeno mais fraco do P5: expressões temporais ambíguas. No P5, o subtipo `ambiguous` ficou em 0.4444 (Qwen 2.5 1.5B) e 0.5778 (Gemma 2 2B) de `avg_field_score`, bem abaixo de durações (~0.87). Aqui cada caso é ambíguo, em 6 subtipos: dia da semana sem data, vaguidade de prazo, fim/começo vago, relativo sem âncora, mês sem ano e data incompleta.

## Condições pareadas (o coração do P6)

Cada caso existe em duas linhas com o mesmo `id`:

| Condição | Texto | `expected_json` |
| --- | --- | --- |
| `no_ref` | A expressão ambígua como escrita (igual ao P5) | A expressão como escrita + `"ambiguous": true` |
| `with_ref` | Mesmo texto precedido de "Hoje é quarta-feira, 9 de dezembro de 2026." | A data resolvida pela referência (AAAA-MM-DD, ou AAAA-MM para mês sem ano) + `"ambiguous": false` |

A pergunta do benchmark é: **dar uma data de referência ajuda os modelos a resolver expressões temporais ambíguas?** A resposta é o delta pareado (`with_ref` menos `no_ref`) por modelo, geral e por subtipo.

## Convenção de resolução (contra 2026-12-09, quarta-feira)

- **Dia da semana:** próxima ocorrência na data de referência ou depois dela (segunda 2026-12-14, terça 2026-12-15, quarta 2026-12-09, quinta 2026-12-10, sexta 2026-12-11, sábado 2026-12-12, domingo 2026-12-13).
- **Relativo com âncora explícita no texto:** resolve a âncora e encadeia o deslocamento (ex.: "consulta para segunda, remarcada para três dias depois" → 2026-12-14 e 2026-12-17).
- **Relativo sem âncora nenhuma:** ancora na data de referência por convenção (ex.: "passou para três dias depois" → 2026-12-12).
- **Mês sem ano:** próxima ocorrência daquele mês na data de referência ou depois, em formato AAAA-MM (ex.: "em março" → 2027-03; "em dezembro" → 2026-12).
- **Fim/começo vago:** "fim do mês" → 2026-12-31, "fim da semana" → 2026-12-13, "começo da semana que vem" → 2026-12-14, "fim do ano" → 2026-12-31, "começo do ano" → 2027-01-01.
- **Exceção:** `vague_soon` não resolve nem com a data de referência ("em breve", "logo", "daqui a pouco" não denotam uma data). Nesses 17 casos, o esperado `with_ref` é idêntico ao `no_ref`. No total, 83 dos 100 casos resolvem com a referência.

As chaves do `expected_json` são as mesmas nas duas condições do mesmo caso — só os valores temporais mudam — para o `field_score` ser comparável entre condições.

## Use na sua IA

Dar a data de referência no prompt não ensinou o modelo a resolver data. No seu agente, resolva data em código ou treine o comportamento, como o P8 fez.

## Arquivos

- `ptbr_ambiguous_temporal_100.csv` (200 linhas: 100 casos × 2 condições)
- `ptbr_ambiguous_temporal_100.jsonl` (200 linhas)
- `build_and_validate.py`

## Schema

| Coluna | Tipo | Descrição |
| --- | --- | --- |
| `id` | string | Identificador único do caso (`ptbr_001` a `ptbr_100`), compartilhado pelas duas condições |
| `domain` | string | `agenda`, `financas_ficticias`, `compras`, `suporte_tecnico`, `logistica` |
| `difficulty` | string | `easy`, `medium`, `hard` |
| `phenomenon` | string | Subtipo de ambiguidade: `bare_weekday`, `vague_soon`, `vague_end`, `relative_no_anchor`, `month_no_year`, `incomplete` |
| `text_ptbr` | string | Texto de entrada em PT-BR (linhas `with_ref` começam com a frase da data de referência) |
| `expected_json` | string | Objeto JSON esperado como saída |
| `notes` | string | Explicação curta do desafio de ambiguidade |

## Distribuição

- 5 domínios × 20 casos cada
- Subtipos: `bare_weekday` 17, `vague_soon` 17, `vague_end` 17, `relative_no_anchor` 17, `month_no_year` 16, `incomplete` 16
- Dificuldade: `easy` 30, `medium` 40, `hard` 30
- Condições: 100 linhas `no_ref` + 100 linhas `with_ref`

## Exemplo de uso (Python)

```python
import csv, json

with open("ptbr_ambiguous_temporal_100.csv", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

# O par de um caso: mesmo id, duas condições
pair = [r for r in rows if r["id"] == "ptbr_001"]
for r in pair:
    print(r["text_ptbr"])
    print(json.loads(r["expected_json"]))
```

## Licença

CC0-1.0 (domínio público).
