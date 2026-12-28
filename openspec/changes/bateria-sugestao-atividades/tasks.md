# Tasks

- [ ] 1. Decisão do Joel: o que a sugestão diz e os textos (depende de decisão; não implementar antes)
- [x] 2. Teste unitário da função pura: cada nível gera a sugestão esperada
  - Feito: `tests/unit/pontuacao/test_bateria_checkin.py::test_fator_calibra_a_meta_do_dia` (parametrizado nos três níveis).
- [ ] 3. Teste unitário: flag desligada, consentimento ausente/retirado ou bateria não informada não geram sugestão
- [ ] 4. Teste de captura de logs: nenhum valor de bateria aparece em log ou evento
- [ ] 5. Teste de integração: apagamento de bateria no encerramento não deixa resíduo da sugestão
- [ ] 6. `make verificar` verde
