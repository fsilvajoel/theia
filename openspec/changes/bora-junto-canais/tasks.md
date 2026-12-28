# Tasks

Marcado: há teste no repositório. Aberto: depende de ambiente real ou não tem teste.

## 1. Sessões de 25 minutos (plano 3)

- [x] 1.1 Regras e casos de uso: `tests/unit/salas`.
- [x] 1.2 Banco, concorrência e APAGAR: `tests/integracao/salas`.
- [x] 1.3 Rotas e privacidade: `tests/unit/salas_api`, `tests/integracao/salas_web`.
- [x] 1.4 Aviso por e-mail e link para desligar: `tests/unit/salas_avisos`, `tests/integracao/salas_avisos`.
- [x] 1.5 Lógica das telas: `portal/src/lib/sala`.
- [ ] 1.6 Conferir as telas da sessão com duas contas em celular físico.
- [ ] 1.7 Receber e desligar o aviso com SMTP real.

## 2. WhatsApp e Muse

- [x] 2.1 Comando `DESAFIO`: `tests/unit/desafios_whatsapp`, `tests/integracao/desafios_whatsapp`.
- [x] 2.2 `ver_desafios`, `marcar_desafio` e aceite: `tests/integracao/muse/test_challenges.py`.
- [ ] 2.3 Conferir o comando em WhatsApp real.
- [ ] 2.4 Conferir as ferramentas com o Muse real.

## 3. Ligar o WhatsApp (plano 4)

- [x] 3.1 Código e casos de uso: `tests/unit/contas/test_whatsapp_link.py`, `tests/integracao/contas/test_whatsapp_link_sql.py`.
- [x] 3.2 Junção e desligamento: `tests/integracao/juncao`.
- [x] 3.3 Recebimento no WhatsApp: `tests/unit/comandos/test_ligar_whatsapp.py`, `tests/unit/conversa/test_comando_ligar.py`.
- [x] 3.4 Rotas e lógica da tela: `tests/unit/api/test_web_whatsapp.py`, `portal/src/lib/whatsapp.test.ts`.
- [x] 3.5 Ponta a ponta: `tests/integracao/ligar_whatsapp`.
- [ ] 3.6 Ligar e juntar dois cadastros próprios com WhatsApp real, antes de abrir a flag.

## 4. Portal instalável

- [x] 4.1 Quando oferecer a instalação: `portal/src/lib/install.test.ts`.
- [ ] 4.2 Instalar em Android e iPhone físicos e conferir ícones.
- [ ] 4.3 Conferir a tela de sem internet e o que o service worker guarda, em build de produção.

## 5. Publicar

- [ ] 5.1 Revisão jurídica do termo.
- [ ] 5.2 Deploy no Coolify com as flags desligadas e ligar uma por vez, com o ok do Joel.
