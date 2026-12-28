# Tasks

## 1. Sem ambiente publicado

- [x] 1.1 `settings.py`, `.env.example`, `docker-compose.yml` e `docker-compose.prod.yml` (`infra/deploy/` é do desenho antigo e não existe): as três URLs opcionais (`SecretStr`), sem valores; teste de settings
- [x] 1.2 Consulta de lembretes atrasados e fila (`todo`, `doing`), com testes para cada limiar, futuro e cancelado, em Postgres de teste
- [x] 1.3 Consulta de jobs `failed` na última hora, com teste
- [x] 1.4 Ligar 1.2 e 1.3 ao check `lembretes-e-fila`; teste: job atrasado gera `/fail`, fila limpa gera `ok`
- [x] 1.5 Estado da instância no adaptador Evolution e regra das 2 leituras; testes com `MockTransport` (`open`, `close`, erro)
- [x] 1.6 Confirmar na documentação oficial (ctx7) os campos de `GET /api/v1/key`; implementar o saldo, com testes (acima, abaixo, sem limite, erro)
- [x] 1.7 Registrar tudo na tarefa periódica, isolando falhas, com teste; `make verificar` verde
- [ ] 1.8 Conferir em dev, com a Evolution local, o formato real de `connectionState`

## 2. Depende do ambiente publicado

- [ ] 2.1 Confirmar em produção que os três checks recebem `ok`
- [ ] 2.2 Após a primeira semana, ajustar os limiares conforme os alarmes falsos
