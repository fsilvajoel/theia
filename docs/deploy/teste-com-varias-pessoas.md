# Testar com 2 pessoas ou mais

Roteiro para o dono, pelo celular. Repo público: nada de e-mail, senha, telefone ou endereço real aqui; tudo vai só no Coolify.

## 1. Criar as contas de teste

No Coolify, cadastrar uma variável e refazer o deploy:

```
LOGIN_CONTAS_TESTE=ana@example.com:escolha-uma-senha,bia@example.com:outra-senha-longa
```

- Formato `email:senha`, separadas por vírgula. O e-mail não precisa existir: é só o nome de entrada.
- Senha com 8 caracteres ou mais, uma por pessoa, só com letras, números e `-` (sem vírgula nem `$`).
- A conta do dono (`LOGIN_FIXO_*`) continua como está.
- Item com erro é ignorado; o log da API mostra `login.contas_teste_ignoradas` com a quantidade.
- Limites: 5 erros de senha por hora por e-mail e 10 a cada 15 minutos por IP.
- Para tirar alguém: apagar o item e refazer o deploy. A sessão aberta dura até 30 dias; para encerrar, a pessoa usa **Conta → Sair de todos os aparelhos**, ou siga o SQL da [seção 3.1 do Bora junto](bora-junto.md).

## 2. Variáveis a ligar

Já ligadas em produção: `WEB_ATIVA`, `DESAFIOS_ATIVOS`, `SALAS_ATIVAS`, `JOGO_UNICO_ATIVO`, `MUSE_ATIVO`.

Ligue uma de cada vez, na ordem, conferindo se `api` e `worker` sobem.

| Variável | O que libera | Precisa de fora |
|---|---|---|
| `LOGIN_CONTAS_TESTE` | As contas de teste | Nada |
| `WEB_CABECALHO_IP` | Limite de tentativas por IP | Borda que sobrescreve o cabeçalho ([seção 4](bora-junto.md)) |
| `META_DIARIA_ATIVA=true` | Meta de pontos (Meu jogo e `META 5`) | Nada |
| `RETROSPECTIVA_ATIVA=true` | Cartão do desafio encerrado (`RETROSPECTIVA_SITE` é o rodapé, opcional) | Nada |
| `NUMERO_TEHIA` | Botão "Abrir a conversa" no portal | O número da Tehia (DDI e DDD) |
| `LIGAR_WHATSAPP_ATIVO=true` | Mesma conta no portal e no WhatsApp. **Juntar contas não tem volta** | Cada pessoa com o próprio WhatsApp |
| `AVISOS_WEB_ATIVOS=true` | Horário na tarefa do portal e avisos no WhatsApp (exige a anterior) | WhatsApp pareado |
| `FECHAMENTO_ATIVO=true` | Resumo do fim do dia no WhatsApp, às 23h55 | WhatsApp pareado |
| `SMTP_HOST`, `SMTP_PORTA`, `SMTP_USUARIO`, `SMTP_SENHA`, `EMAIL_REMETENTE` | Entrar por link no e-mail e o aviso "alguém começou" | Provedor de e-mail com SPF e DKIM. Porta 587 (STARTTLS) ou 465 |
| `ADMIN_WEB_EMAILS` e `ADMIN_TOTP_SECRET` | Área administrativa | Aplicativo autenticador ([admin-ia.md](admin-ia.md)) |
| `CONVERSA_IA_ATIVA=true` e `CONVERSA_IA_NUMEROS` | IA que entende frases livres no WhatsApp | Chave da OpenRouter (custo por uso). Comece só pelo seu número |
| `MUSE_OAUTH_REDIRECT_URIS` | Ligar o Muse | Endereço de retorno real da Meta ([conector](../conector-muse.md)) |

Não precisam ser ligadas: `COBRANCA_ATIVA` (falta o provedor), `GUILDAS_ATIVAS`, `CARDS_ATIVOS` e `BATERIA_ATIVA` (ficam sem efeito com o jogo único) e `CUTUCADA_ATIVA` (texto ainda da campanha antiga).

## 3. Roteiro (20 minutos, com 2 a 4 pessoas)

Antes: no celular de cada um, abrir o portal. "Adicionar à tela inicial" deixa com cara de app.

1. **Entrar** (todos): e-mail e senha, escolher apelido, aceitar o termo. Em **Juntos → O que dá para fazer** está tudo o que está ligado.
2. **Privado** (todos): em **Meu espaço**, anotar uma tarefa com um nome que só você reconheça, mudar o peso, tocar em **Fiz**. Ver o dia ativo em **Meu jogo**.
3. **Criar o desafio** (pessoa 1): **Juntos → Criar desafio**, começando hoje. O primeiro de cada pessoa é grátis, com 4 vagas. **Copiar link** e mandar para os outros.
4. **Entrar** (pessoas 2 a 4): abrir o link, **Entrar no desafio**.
5. **Marcar** (todos): **Estudei hoje**. Cada um vê o placar e as novidades; tocar na palma do outro.
6. **Bora junto** (2 pessoas): dentro do desafio, **Bora junto**. Ver o nome do outro e o relógio. Depois de 25 minutos, responder como foi (só você vê).
7. **Conferir a privacidade** (todos): ninguém vê o nome da tarefa do passo 2 em nenhuma tela.
8. **Total do grupo:** aparece com 4 pessoas, e a marcação entra no placar na hora.
9. **WhatsApp** (com `LIGAR_WHATSAPP_ATIVO`): **Conta → Pedir código**, mandar a mensagem, responder `1`, voltar e **Confirmar**. No WhatsApp: mandar "comprar pão", `LISTA`, `DESAFIO`, "tira o pão", `DESFAZ`, `AJUDA`.
10. **Lembrete** (com `AVISOS_WEB_ATIVOS`): anotar no portal com horário daqui a 3 minutos e responder ao aviso.
11. **Muse** (se o endereço de retorno estiver cadastrado): seguir os três passos em **O que dá para fazer**.

Coisas que levam dias: o cartão do desafio sai 2 dias depois do último dia; a "turma" aparece depois de **Repetir desafio**.

**Segundo desafio da mesma pessoa** (ou grupo com mais de 4): aparece "Aguardando liberação" com um código. No *Terminal* do contêiner `api`:

```sh
python -m tehia.apps.worker.desafios_admin liberar <código>
```

## 4. O que anotar

- Onde a pessoa travou ou não entendeu o próximo passo.
- Se voltou no 3º dia (`python -m tehia.apps.worker.desafios_admin resumo`).
