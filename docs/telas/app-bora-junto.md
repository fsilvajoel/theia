# App da Tehia: mapa de telas (Bora junto)

App oficial: o portal web (`portal/`), pensado para o celular e instalável pelo navegador. Autoridade de produto: `docs/superpowers/specs/2026-12-27-bora-junto-design.md`. O que o desenho não define está marcado como **[proposta]**.

## Comum a todas
- Carregando: esqueleto com o formato da tela e "Carregando…" para o leitor de tela.
- Sem internet: faixa no topo com o app aberto; tela própria (`offline.html`) quando a página não abre. **[proposta]**
- Sessão vencida: volta a Entrar guardando o destino.
- Navegação: Início, Meu espaço e Conta. Embaixo no celular, no topo em tela larga. **[proposta]**
- Tema claro ou escuro conforme o aparelho. **[proposta]**

## Telas

| Tela | Rota | Vazio | Erro | Sucesso | Existe | Falta |
|---|---|---|---|---|---|---|
| Apresentação | `/conheca` | — | — | leva a Entrar | nova | **[proposta]**: quem abre `/` sem sessão cai aqui |
| Entrar | `/entrar` | formulário | e-mail inválido, muitas tentativas, falha no envio | "Olhe seu e-mail" e reenvio em 60 s | sim | — |
| Confirmar | `/entrar/confirmar` | link ausente | link vencido, falha, já há sessão | entra no destino | sim | — |
| Cadastro | `/cadastro` | formulário | apelido recusado, caixas não marcadas | segue ao destino | sim | — |
| Início | `/` | sem desafios, sem tarefas | recarregar desafios e tarefas | festa ao concluir | sim | convite para instalar |
| Meu espaço | `/espaco` | "Nada por aqui" | falha ao listar ou salvar, lista cheia | festa, "Feito hoje" | sim | — |
| Conta | `/conta` | — | apelido, sair, apagar | "Apelido salvo" | sim | WhatsApp, avisos e Muse (parte 2) |
| Criar desafio | `/desafios/novo` | — | data inválida, talvez criado | abre o desafio | sim | — |
| Convite | `/convite/{token}` | — | convite vencido, grupo cheio, entrada fechada | entra no grupo | sim | — |
| Desafio | `/desafios/{id}` | sem novidades | não encontrado, recarregar | marcação, palmas, fim | sim | "Bora junto" (parte 2) |
| Termo | `/termo` | — | — | leitura | sim | — |
| Sem internet | `offline.html` | — | — | "Tentar de novo" | nova | — |
| Sessão (parte 2) | dentro do desafio | "Você começou. Quem chegar entra com você." | sessão encerrada, falha ao entrar | resposta em particular | não | relógio do servidor, quem está, "Fiz / Avancei / Travei" |

## Regras que as telas mantêm
- "Só você vê" em tudo que é pessoal.
- Total e meta do grupo só quando a API manda (4 ou mais participantes).
- Ninguém com 0 ponto aparece para os outros.
- Nenhum service worker guarda resposta de `/api` nem página com dado pessoal.
