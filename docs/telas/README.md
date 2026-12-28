# Telas do produto (mockups)

Produto: **Tehia**. Os dois PNGs são ilustrações antigas do canal WhatsApp, úteis como referência de tom; mostram coisas que o produto não faz (como "quebra isso"). As telas do app estão em [app-bora-junto.md](app-bora-junto.md).
Todas as conversas usam uma interface de mensageiro genérica, com a faixa "Ilustração: conversa no WhatsApp", sem logo nem identidade visual oficial do WhatsApp. Nomes e dados são fictícios.

| Arquivo | O que mostra |
|---|---|
| 02_checkin_manha.png | Check-in das 8h com compromissos e até 3 tarefas, caminho "Hoje tô sem energia" (escolher uma só) e "o que falta hoje?". |
| 04_brain_dump.png | Áudio vira lista confirmada por botões, "quebra isso" vira passos de minutos e captura rápida por texto. |

Fontes editáveis (HTML/CSS sem dependências e scripts Python que os geram) em `fonte/`. Para regerar um PNG:
`google-chrome --headless=new --no-sandbox --disable-gpu --hide-scrollbars --window-size=1600,1000 --screenshot=saida.png file:///caminho/arquivo.html`
