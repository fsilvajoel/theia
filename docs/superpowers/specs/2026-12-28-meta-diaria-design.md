# Meta diária no jogo único

Continua os [recursos complementares](2026-12-28-recursos-complementares-design.md): vem depois dos pontos do dia. Vale com `JOGO_UNICO_ATIVO=true` e a flag nova `META_DIARIA_ATIVA=true` (padrão `false`; desligada, nada muda).

## Escolhas do MVP

- **Meta em pontos, fixa e opcional.** A pessoa escolhe um número (de 3 a 1000) e ele vale todo dia, até mudar ou tirar. Sem escolha, não há meta nem cobrança. Guardada em `usuarios.meta_diaria` (nulo = sem meta).
- **Nenhuma pergunta automática.** Não há pergunta no check-in nem no cadastro; quem quer, pede.
- **Sem sugestão calculada.** O texto só diz que 5 pontos é um bom começo. A sugestão pela bateria (0 a 100) fica para depois: a bateria está desligada no jogo único e a meta não depende dela.
- **Só para a própria pessoa.** Não entra em turma, desafio, ranking, cartão, resumo do fim do dia nem Muse. Não muda dias ativos, sequência, coringa nem resgate: fazer qualquer coisa continua contando o dia.
- **Sem culpa.** Abaixo da meta aparece só "3 de 5"; ao chegar, uma frase curta.

## WhatsApp

- `META`: mostra a meta, os pontos de hoje e como mudar.
- `META 5`: escolhe 5. Abaixo de 3, vira 3 e a Tehia explica.
- `SEM META`: tira a meta.
- A resposta do "Fiz" e o `PROGRESSO` mostram "pontos de meta" quando há meta.
- Só vale a mensagem inteira e digitada pela pessoa (encaminhada não conta).

## Portal

Na aba "Meu jogo", logo depois dos pontos: a meta de hoje ("3 de 5 pontos"), um campo para escolher e o botão para tirar. API: `GET /api/meta` e `POST /api/meta` (`{"goal": 5}` ou `{"goal": null}`), 404 com a flag desligada.

## Dados

Migração `0039_meta_diaria` (coluna nova, sem tocar nas existentes). Ao juntar contas, fica a meta da conta que permanece; se ela não tiver, a da outra. `APAGAR` leva junto. A tabela `dias.meta`, do jogo antigo, não é usada.
