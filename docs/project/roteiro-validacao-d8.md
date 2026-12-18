# Roteiro de validação D8 (até 20/12)

Dois itens que dependem de gente: voto real da enquete (desafio 2.1) e ensaio em tempo real com 10 pessoas (10.1). Nada aqui foi executado: nenhuma mensagem real foi enviada.

## 2.1 Voto real da enquete

### Conferido sem envio (17/12)

- O `adaptadores/evolution/voto.py` lê `message.pollUpdateMessage.vote.selectedOptions` quando `messageType` é `pollUpdateMessage`. Isso bate com o código-fonte da Evolution API 2.3.8 (`whatsapp.baileys.service.ts`, tratamento de `pollUpdateMessage` em `messages.upsert`): a Evolution decifra o voto e troca os hashes por nomes de opção.
- Envio: `sendPoll` com `name`, `selectableCount: 1` e `values`, como em `cliente.py`.
- Ressalva a observar no teste real: a Evolution só troca hashes por nomes se achar a enquete original (e o segredo dela) no próprio armazenamento. Se não achar, `selectedOptions` chega com bytes e não com texto, e `opcao_votada` devolve `None` (sem opção válida) ou, no pior caso, um texto estranho. Confira o rótulo que chega.
- A consulta ao Context7 não rodou (cota mensal esgotada); a conferência veio do código-fonte da tag 2.3.8.

### Para o Joel (no celular, número de teste)

1. Avisar o Claude que está pronto (só então o ambiente de teste sobe com `ENQUETE_ATIVA=true`; produção continua `false`).
2. Receber a enquete no número de teste e votar em uma opção.
3. Votar de novo em outra opção e depois retirar o voto.
4. Conferir se a Tehia reage como se tivesse digitado o número da opção.

### Critério de aceite

- Voto em opção única vira a resposta certa (1, 2, 3 ou 4).
- Voto retirado ou não decifrado não gera resposta nem erro; a reserva numerada continua valendo.
- O rótulo recebido nos logs é o nome da opção, nunca bytes ou hash.
- Depois do teste, `ENQUETE_ATIVA` volta a `false`, até o ok do Joel para ligar.

## 10.1 Ensaio em tempo real com 10 pessoas

Em tempo real, sem calendário acelerado (D8). Ninguém foi convidado; quem convida é o Joel.

### Antes

- [ ] Ambiente de ensaio no ar com as chaves da D7 (sem `ENQUETE_ATIVA`, `ECO_ATIVO` e `DEMO_ATIVA`) e banco separado.
- [ ] Número da Tehia, `URL_PUBLICA` e `BATERIA_ENCERRAMENTO` configurados.
- [ ] 10 pessoas confirmadas pelo Joel, cada uma sabendo que é um teste e que pode mandar APAGAR.
- [ ] Mensagem de convite pronta, com o código ENTRAR.
- [ ] Quem acompanha os logs e quem recebe os relatos definidos.

### Durante (ordem sugerida)

- [ ] Todas mandam a primeira mensagem; cadastro e consentimento funcionam; ninguém fica sem resposta.
- [ ] Cada pessoa anota uma tarefa por texto (algumas por áudio).
- [ ] Lembrete de 3 toques chega; "Fiz", "Adiar 15 min" e "Hoje não" respondem certo.
- [ ] Pontos e meta do dia aparecem após "Fiz".
- [ ] Check-in da manhã chega no horário de cada fuso.
- [ ] Resumo noturno chega às 23h55 locais e não culpa ninguém.
- [ ] Comandos PAUSAR, VOLTAR, AJUDA e APAGAR funcionam.
- [ ] Convite e cutucada: uma pessoa convida outra por ENTRAR.
- [ ] Guildas: aviso só no dia 8 da turma; criar, entrar por código e RANKING (usar `GUILDAS_BLOQUEIO_DIA8=false` só no ensaio, se for testar antes).

### Depois

- [ ] Anotar falhas, mensagens duplicadas e atrasos de lembrete.
- [ ] Perguntar a cada pessoa: algum texto soou como culpa? Foi insistente demais?
- [ ] Conferir no banco que APAGAR removeu os dados e que a bateria respeitou a data de encerramento.
- [ ] Decidir com o Joel o que bloqueia o dia 02/01.
