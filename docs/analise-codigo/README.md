# Análise de código (Archify) — Tehia

- **Data:** 2026-12-27 · **Archify:** 3.4.0 · **Base:** commit `2c36d49`, árvore de trabalho
- **Visualização:** [index.html](index.html) · [Diagrama de arquitetura](arquitetura.html)

> **Retrato antigo:** feito no commit `2c36d49`, antes do Bora junto (conta web, desafios, salas, cobrança) entrar na `main`. Números, achados e diagrama não descrevem o código atual.

> Este é só o compilado dos resultados. Relatórios brutos e JSONs ficam fora do repositório (`.archify/`).

## Escopo e limites

| Análise | Escopo | Arquivos analisados | Observações |
|---|---|---|---|
| Backend Python | raiz do repo, `pyright-parser` 1.1.414 | 311 (205 excluídos por papel: testes/gerados) | Regras: ciclo de imports, hub, concentração, vazamento interno, complexidade |
| Portal TypeScript | `portal/`, TypeScript 5.9.3 | 14 (1 excluído) | Mesmas regras |

## Resumo

| Análise | Erros | Avisos | Infos |
|---|---|---|---|
| Backend Python | 0 | 5 | 6 |
| Portal TypeScript | 0 | 0 | 0 |

## Achados — Backend Python

| Arquivo:linha | Tipo | Severidade | Detalhe |
|---|---|---|---|
| `src/tehia/apps/worker/demo.py:354` ↔ `demo_sql.py:38` | ciclo de imports | aviso | import tardio em `demo.py` (`open_ports`) e `demo_sql.py` importa `demo` no topo |
| `src/tehia` | concentração | aviso | 87% das linhas (14.868 de 17.145, 287 arquivos); fato estático, não defeito |
| `src/tehia/adaptadores/evolution/normalizador.py:70` | complexidade | info | `_normalizar_evento_evolution`, CC 24 |
| `src/tehia/adaptadores/evolution/normalizador.py:143` | complexidade | info | `_normalizar_payload_legado`, CC 18 |
| `src/tehia/modulos/conversa/app/executor.py:200` | complexidade | info | `ExecutorEfeitos._executar`, CC 16 |
| `src/tehia/modulos/crise/deteccao/dominio/detector.py:112` | complexidade | info | `_carregar`, CC 15 |
| `src/tehia` (`__init__.py`) | vazamento interno | info | 41 imports chegam a 32 arquivos internos sem passar pela entrada do pacote |

**Ruído (fora do ranking):** 4 avisos e 1 info em `.claude/skills/archify/.../cpp/extract.py` (`main` CC 71, `collect_calls` CC 34, `flags` CC 25, `collect_functions` CC 17) são código da própria skill Archify, não do produto.

## Achados — Portal TypeScript

Nenhum. Sem ciclos, hubs, vazamentos nem funções complexas em 14 arquivos.

## Métricas principais

- Python: 311 arquivos, 1.250 imports externos não resolvidos (dependências), 6 módulos no grafo, 0 erros de parse. Outras linguagens detectadas na raiz: TS (467 arquivos, analisados à parte no portal), Java/Go/Rust (1 cada, na skill).
- TS: 14 arquivos, 5 módulos, 21 imports externos, 0 erros de parse. Veredito: nada encontrado.
- Prioridades sugeridas (Python): ciclo `demo`/`demo_sql`, normalizador Evolution, `_executar` do executor.

## Lacunas

- **Boundaries** não configurados: sem checagem de fronteiras entre módulos.
- **Duplicates** não rodou: duplicação de código não avaliada.
- Testes e código gerado excluídos; complexidade em testes não foi medida.
- Análise estática: não prova comportamento em tempo de execução (ex.: ordem de import do ciclo).
- Arquivos TS da raiz (467) não entraram na análise Python; só `portal/` foi analisado em TS.
- O diagrama de arquitetura (do WhatsApp à resposta) é um artefato à parte, não uma métrica.
