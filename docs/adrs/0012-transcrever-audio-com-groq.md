---
status: accepted
date: 2026-12-11
decision-makers: Joel
---

# Transcrever áudios com Groq, com Cloudflare Workers AI de reserva

## Contexto e problema

As pessoas mandam áudios curtos em português pelo WhatsApp. O áudio não pode ser guardado. Como transcrever no piloto?

## Fatores de decisão

* Custo zero ou muito baixo no piloto.
* Não treinar com os dados.
* Não guardar áudio.

## Opções consideradas

* Groq (`whisper-large-v3-turbo`)
* Cloudflare Workers AI
* faster-whisper no servidor próprio
* Gemini no plano gratuito

## Resultado da decisão

Opção escolhida: "Groq, com Cloudflare Workers AI de reserva", porque o plano gratuito atende o piloto, aceita o formato de áudio do WhatsApp e não treina com os dados. Com 2.000 usuários o custo estimado é de US$ 8/mês.

Regras:

* A transcrição fica atrás de uma porta; provedor e chave são configuração (ADR 0014).
* Zero Data Retention ligado no Groq.
* O áudio é processado em memória e descartado, sem ir para disco nem log.

### Consequências

* Bom, porque o piloto não tem custo de transcrição.
* Bom, porque trocar de provedor é trocar o adaptador.
* Ruim, porque há transferência internacional de dados.
* Ruim, porque o limite do plano gratuito pode mudar sem aviso.

### Confirmação

Antes do piloto, conferir os limites no console do Groq e testar o áudio do WhatsApp também na reserva.

## Mais informações

* Há relato, não confirmado na página oficial, de redução do plano gratuito em 14/12/2026.
* O Gemini gratuito foi descartado porque usa os dados para treino.
