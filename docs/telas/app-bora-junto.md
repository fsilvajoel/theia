# App da Tehia: mapa de telas (Bora junto)

App oficial: o portal web (`portal/`), pensado para o celular e instalável pelo navegador; ainda não publicado. Autoridade de produto: `docs/superpowers/specs/2026-12-27-bora-junto-design.md`.

## Comum a todas
- Carregando: esqueleto com o formato da tela e "Carregando…" para o leitor de tela.
- Sem internet: faixa no topo com o app aberto; tela própria (`offline.html`) quando a página não abre.
- Sessão vencida: volta a Entrar guardando o destino.
- Navegação: Início, Meu espaço e Conta. Embaixo no celular, no topo em tela larga.
- Tema claro ou escuro conforme o aparelho.

## Telas

| Tela | Rota | Vazio | Erro | Sucesso |
|---|---|---|---|---|
| Apresentação | `/conheca` (quem abre `/` sem sessão cai aqui) | — | — | leva a Entrar |
| Entrar | `/entrar` | formulário | e-mail inválido, muitas tentativas, falha no envio | "Olhe seu e-mail" e reenvio em 60 s |
| Confirmar | `/entrar/confirmar` | link ausente | link vencido, falha, já há sessão | entra no destino |
| Cadastro | `/cadastro` | formulário | apelido recusado, caixas não marcadas | segue ao destino |
| Início | `/` | sem desafios, sem tarefas | recarregar | festa ao concluir |
| Meu espaço | `/espaco` | "Nada por aqui" | falha ao listar ou salvar, lista cheia | "Feito hoje" |
| Conta | `/conta` (apelido, WhatsApp, avisos, sair, apagar) | — | apelido, sair, apagar | "Apelido salvo" |
| Criar desafio | `/desafios/novo` | — | data inválida, talvez criado | abre o desafio |
| Convite | `/convite/{token}` | — | vencido, grupo cheio, entrada fechada | entra no grupo |
| Desafio | `/desafios/{id}` (cartão e cobrança) | sem novidades | não encontrado, recarregar | marcação, palmas, fim |
| Sessão | `/desafios/{id}/sala` | "Você começou. Quem chegar entra com você." | sessão encerrada, falha ao entrar | resposta em particular |
| Avisos | `/avisos/desligar` | — | link inválido | avisos desligados |
| Termo | `/termo` | — | — | leitura |
| Sem internet | `offline.html` | — | — | "Tentar de novo" |

## Regras que as telas mantêm
- "Só você vê" em tudo que é pessoal.
- Total e meta do grupo só quando a API manda (4 ou mais participantes).
- Ninguém com 0 ponto aparece para os outros.
- Nenhum service worker guarda resposta de `/api` nem página com dado pessoal.
