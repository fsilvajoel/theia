# Design

Arquivos prováveis:
- `modulos/pontuacao/dominio/bateria.py` e `casos_de_uso/bateria.py` (nível do dia, gate de consentimento).
- Novo caso de uso puro em `modulos/pontuacao/casos_de_uso/` que mapeia nível para sugestão.
- `apps/worker/checkin.py`: onde `PerguntaMetaSQL` já usa `dia.meta`; a sugestão entra no mesmo ponto, depois da pergunta da bateria.
- `modulos/conversa/textos/pt_br.toml`: textos `checkin.bateria.*`.

Abordagem: função pura nível -> sugestão, coberta por testes; flag lida por `LeituraConfiguracaoPort` (`bateria_ativa`), nunca por `Settings` direto. Nenhum valor de bateria em logs.
