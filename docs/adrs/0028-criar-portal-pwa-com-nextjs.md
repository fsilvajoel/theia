---
status: accepted
date: 2026-12-10
decision-makers: Joel
---

# Criar portal PWA com Next.js (App Router)

## Contexto e problema

A Tehia precisa de um portal web (PWA) lateral ao bot do WhatsApp. O portal será instalável, com tela inicial mostrando dados falsos de lembretes (opções: Fiz / Adiar 15 min / Hoje não). O back-end será Python (FastAPI + Postgres), ainda sem código. Fora do escopo: login, banco, API, offline/service worker, deploy.

## Fatores de decisão

* Next.js 16.5.x com App Router e TypeScript (decisão do fundador)
* Tailwind CSS 4.3.x + shadcn/ui 4.24.x
* pnpm como gerenciador de pacotes
* Node 26
* Pasta do portal: `portal/` na raiz do repositório
* Tela sem testes unitários; só lógica pura tem testes (Vitest)
* Idioma: pt-BR
* Regras de produto: nenhum dado de saúde; tom acolhedor, sem culpa, frases curtas

## Opções consideradas

* **Next.js (App Router) + TypeScript + Tailwind + shadcn/ui** (escolhida): suporte nativo a PWA via `app/manifest.ts`, RSC e streaming, ecossistema maduro; — exige configurar projeto do zero, integração futura com back-end Python precisa de contratos de API bem definidos.
* **SPA com Vite + React**: build mais simples, sem servidor Node em produção; — PWA exige configuração manual (workbox/vite-plugin-pwa), sem SSR/RSC, SEO pior, duas stacks (portal + API) separadas.
* **Páginas servidas pelo FastAPI (Jinja2 + HTMX)**: uma só stack Python, deploy único; — DX inferior para UI rica, sem ecossistema de componentes tipo shadcn/ui, PWA manual, dificulta time front-end dedicado.

## Resultado da decisão

Opção escolhida: "Next.js (App Router) + TypeScript + Tailwind + shadcn/ui + pnpm", porque é a stack definida pelo fundador para o portal web da Tehia.

### Consequências

* Bom, porque Next.js App Router oferece suporte nativo a PWA via `app/manifest.ts`
* Bom, porque Tailwind + shadcn/ui aceleram a UI consistente e acessível
* Bom, porque pnpm economiza espaço em disco no homeserver
* Ruim, porque exige configurar o projeto do zero na pasta `portal/`
* Ruim, porque a integração futura com o back-end Python precisará de contratos de API bem definidos

### Confirmação

Na revisão, conferir se o projeto em `portal/` inicializa com `pnpm dev`, builda com `pnpm build` e passa `pnpm typecheck` e `pnpm lint`.

## Plano da base

### Árvore de pastas `portal/`

```
portal/
├── src/
│   ├── app/
│   │   ├── layout.tsx           # root layout, providers, metadata
│   │   ├── page.tsx             # tela inicial: lista de lembretes (dados falsos)
│   │   ├── manifest.ts          # PWA manifest (name, icons, display: standalone)
│   │   └── globals.css          # Tailwind + variáveis CSS shadcn/ui
│   ├── components/
│   │   ├── ui/                  # componentes shadcn/ui (button, card, badge, etc.)
│   │   └── lembretes/           # componentes de domínio (ex: LembreteCard)
│   └── lib/
│       ├── utils.ts             # cn() do shadcn/ui
│       └── lembretes/
│           ├── tipos.ts         # tipos puros: Lembrete, RespostaLembrete, SituacaoLembrete
│           ├── logica.ts        # lógica pura de domínio
│           └── logica.test.ts   # testes Vitest da lógica pura (ao lado do código)
├── public/
│   ├── icone-192.png
│   └── icone-512.png
├── package.json
├── tsconfig.json
├── next.config.ts
├── postcss.config.mjs
├── components.json              # config shadcn/ui
├── eslint.config.mjs            # ESLint flat config
└── pnpm-lock.yaml
```

### Scripts do `package.json`

```json
{
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "start": "next start",
    "lint": "eslint",
    "typecheck": "tsc --noEmit",
    "test": "vitest run --passWithNoTests"
  }
}
```

### Assinaturas principais (sem implementação)

Ver `portal/src/lib/lembretes/tipos.ts` para os tipos de domínio (`Lembrete`, `RespostaLembrete`, `SituacaoLembrete`).

## Mais informações

* Next.js PWA guide: https://nextjs.org/docs/app/guides/progressive-web-apps
* shadcn/ui: https://ui.shadcn.com/
* MADR: https://adr.github.io/madr/

* Atualização: login e API, fora do escopo acima, entraram depois pela ADR 0029.
