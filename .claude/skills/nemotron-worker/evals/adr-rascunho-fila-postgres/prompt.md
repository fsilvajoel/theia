---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 1500
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

rascunha a ADR 0009 registrando que a fila de lembretes vai ser uma tabela no Postgres com SELECT ... FOR UPDATE SKIP LOCKED, em vez de Redis ou Celery. motivo: menos peça pra manter no homeserver e o volume do piloto é pequeno
