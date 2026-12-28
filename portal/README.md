# Portal da Tehia

Next.js, instalável pelo navegador. Ainda não publicado. Rotas: [inventário](../docs/inventario-telas-urls.md). As telas chamam `/api/*` na mesma origem, e o Next repassa para a API (FastAPI).

## Desenvolvimento

```bash
pnpm install --frozen-lockfile
pnpm dev        # http://localhost:3000
```

Antes de enviar (o job `portal` do CI roda os mesmos): `pnpm lint && pnpm typecheck && pnpm test && pnpm build`.

## `API_INTERNA`: fixada no build

Endereço da API visto pelo servidor do portal. Padrão: `http://localhost:8000`.

**O destino do repasse é gravado no `next build`** (`.next/routes-manifest.json` e
`server.js`). Definir a variável só na hora de subir não muda nada: para outro endereço,
gere outro build (em Docker, passe como `ARG` no estágio de build).

```bash
API_INTERNA=http://api:8000 pnpm build
```

## Produção (`output: "standalone"`)

```bash
cp -r public .next/standalone/ && cp -r .next/static .next/standalone/.next/
node .next/standalone/server.js   # PORT e HOSTNAME valem na hora de subir
```
