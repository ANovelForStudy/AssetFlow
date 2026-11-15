# AssetFlow frontend

Nuxt 4, Vue, Tailwind CSS and TanStack Query provide the authenticated asset library and role administration interface. Product flows use the real API through the same-origin Nginx gateway.

## Run locally

```bash
docker compose -f ../infrastructure/compose/compose.yaml up -d --build
```

Open `http://localhost:8080`. Follow the [repository guide](../README.md) to generate local secrets and provision an administrator first.

## Checks

```bash
bun install --frozen-lockfile
bun --bun node_modules/nuxt/bin/nuxt.mjs prepare
bun --bun node_modules/vitest/vitest.mjs run
bun --bun node_modules/nuxt/bin/nuxt.mjs typecheck
bun run format:check
```

## Architecture

`use-session.ts` owns PKCE and the in-memory access token; refresh credentials remain in HttpOnly cookies. `use-api.ts` attaches authorization and retries after refreshing an expired access token. Asset queries use the backend contract in `repositories/assets.http.ts`. UI permissions improve navigation; the API enforces authorization independently. There is no demo login or mock catalogue.
