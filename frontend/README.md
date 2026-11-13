# AssetFlow frontend

Nuxt 4 dashboard prototype for AssetFlow. It uses a mock repository by design, so it can demonstrate the user experience before the backend contracts are final.

## Run locally

```bash
bun install
bun run dev
```

Open `http://localhost:3000/assets`.

## Checks

```bash
bun run test
bun run typecheck
docker compose --profile checks run --rm frontend-checks
```

## Architecture

`repositories/assets.repository.ts` is the single mock boundary. Replace it with an HTTP implementation that calls the API Gateway after its OpenAPI contract is available. Translation messages live in `i18n/locales`, and all visual tokens are CSS custom properties with light and dark theme values.
