---
status: accepted
date: 2026-12-11
decision-makers: Joel
---

# Criar um módulo de painel de controle para configurar a aplicação

## Contexto e problema

Provedores, chaves de API, variáveis e o comportamento do bot vão mudar durante o produto. Como ajustar isso sem editar código nem arquivos no servidor?

## Fatores de decisão

* Trocar LLM e transcrição sem novo deploy.
* Guardar chaves com segurança.
* Gerir o bot por uma interface.

## Opções consideradas

* Módulo de painel de controle no produto
* Configuração só por variáveis de ambiente

## Resultado da decisão

Opção escolhida: "módulo de painel de controle no produto", porque a configuração e a gestão do bot passam a ter interface própria e fazem parte do produto.

Regras:

* O painel é um módulo do monólito, com API em FastAPI e telas no app Next.js.
* Cobre no mínimo: LLM, transcrição, chaves de API, variáveis de configuração e gestão do bot.
* Os demais módulos leem a configuração por uma interface, nunca direto das tabelas do painel.
* Chaves são cifradas no banco, nunca exibidas por inteiro e nunca registradas em log.
* Só administradores acessam, com MFA, e toda alteração é registrada.
* O protocolo de crise não pode ser desligado pelo painel.

### Consequências

* Bom, porque ajustes não exigem deploy.
* Bom, porque há um registro de quem mudou o quê.
* Ruim, porque é mais um módulo para construir antes e durante o MVP.
* Ruim, porque guardar chaves no banco aumenta a responsabilidade de segurança.

### Confirmação

Na revisão, conferir se trocar o modelo ou a chave pelo painel tem efeito sem novo deploy e se nenhuma chave aparece em respostas ou logs.

## Mais informações

* A chave mestra que cifra as demais continua em variável de ambiente.
* O escopo detalhado será especificado no OpenSpec.
* Nota (11/12/2026): o painel foi adiado para janeiro. Na base de dezembro, a configuração e as flags ficam em variável de ambiente ou tabela SQL, e o esqueleto tem só API e worker. A decisão do módulo continua valendo.
