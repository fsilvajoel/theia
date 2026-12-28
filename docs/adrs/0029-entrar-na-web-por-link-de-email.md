---
status: proposed
date: 2026-12-27
decision-makers: Joel
---

# Entrar na web por link de e-mail

## Contexto e problema

O Bora junto põe a web no centro: a pessoa cria desafio, convida e acompanha o grupo pelo navegador, sem depender do WhatsApp. A ADR 0028 deixou login e API de fora do portal. Para a web ter contas, é preciso decidir como a pessoa entra. O desenho (`docs/superpowers/specs/2026-12-27-bora-junto-design.md`, seção 5) pede entrada que funcione sem telefone, sem senha.

## Fatores de decisão

* A entrada funciona sem telefone e sem WhatsApp
* Sem senha para a pessoa guardar nem recuperar
* Link de uso único, com validade de 15 minutos, e só o resumo do segredo no banco
* Leitores automáticos de e-mail não gastam o link
* Mesma origem para o portal e a API, sem CORS
* Provedor de e-mail barato e trocável por porta, sem receber conteúdo de tarefa

## Opções consideradas

* **Link de uso único por e-mail** (escolhida)
* **Senha** (rejeitada pelo desenho: "sem senha")
* **Provedor externo** (login social): não foi detalhado no desenho; registrado aqui como alternativa não adotada

## Resultado da decisão

Opção escolhida: "link de uso único por e-mail", porque entra sem senha e sem telefone, e funciona com o provedor de e-mail trocável por porta.

Decisões que acompanham:

* Link `<WEB_URL_BASE>/entrar/confirmar#token=...`: o token fica no fragmento, que não vai ao servidor. A página exige um toque para confirmar.
* Validade de 15 minutos. Reenvio só após 60 segundos, e o anterior deixa de valer.
* Sessão em cookie `__Host-tehia`, `HttpOnly`, `Secure` e `SameSite=Lax`, válida por 30 dias e revogável.
* Mesma origem: o Next.js repassa `/api/*` ao FastAPI, com `API_INTERNA`. A API fica na rede interna, salvo rotas já públicas.
* Escritas na API exigem `Origin` igual a `WEB_URL_BASE`.

### Consequências

* Bom, porque a pessoa entra sem senha e sem telefone
* Bom, porque o link de uso único e o resumo do segredo no banco limitam o estrago de vazamento
* Bom, porque a mesma origem dispensa CORS e mantém a sessão com cookie seguro
* Ruim, porque depende de e-mail chegando; sem outro canal de entrada no MVP
* Ruim, porque o limite por IP só funciona se o IP real chegar à API pelo repasse do portal
* Ruim, porque exige provedor de e-mail com SPF e DKIM, a contratar com ok do Joel

### Confirmação

Na revisão, conferir: o link não é gasto ao abrir a página; o cookie tem os quatro atributos; `Origin` de outra origem é recusado; o limite de pedidos responde `muitas_tentativas`; e o IP real chega à API.

## Mais informações

* Desenho do Bora junto: `docs/superpowers/specs/2026-12-27-bora-junto-design.md`, seções 5 e 7.
* Mudança OpenSpec: `openspec/changes/bora-junto-mvp/`.
* ADR 0028: portal PWA com Next.js.
