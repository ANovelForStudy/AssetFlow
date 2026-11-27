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

## User journeys

- Login and registration use the same-origin identity API. GitHub and Google buttons reflect provider configuration; real provider credentials are needed to activate them.
- The library offers three card sizes and a table, theme and sort preferences stored per user in this browser. Preferences do not synchronize across devices.
- Search debounces input and preserves previous results during refetch. Elasticsearch searches filenames, not file contents.
- Upload and delete actions depend on effective permissions. Role labels are informational; custom roles work through their permissions rather than hard-coded role names.
- Administration appears only with the relevant user/role permissions. Session permissions refresh on focus and periodically; query caches clear on logout.
- Asset statuses are displayed in uppercase; server values remain lowercase in the contract.

Use the root guide's `--demo-prefix` command to create viewer, member and admin accounts without touching PostgreSQL manually. Viewers see their own library, which is empty for a newly provisioned viewer because sharing is not implemented.

## API and deployment boundaries

Nginx serves the generated SPA and proxies `/api/auth` and `/api/assets`. Backend addresses and database credentials are never shipped to the browser. Protected page navigation is a convenience, not an authorization boundary; APIs validate every protected operation independently.

MongoDB's technical metadata is available through the asset API but does not yet have a frontend inspector. OTel currently instruments backend services only. Kibana is a separate localhost administrator interface, not a link that grants normal application users infrastructure access.

Unit tests use Vitest for behavior such as permissions, preferences and request state. Type checking and formatting are separate checks. The Docker build generates the deployable frontend; test execution is not silently skipped into that image build.

## Team workspace UI

`/workspaces` creates teams and collections, manages scoped member roles and issues/revokes invitations. `/join` accepts a single-use fragment-based invitation after login. `/collections/:id` lists/searches shared assets and offers uploads to editors. File detail actions come from the server's effective resource permissions, independently of global account roles. Query keys include identity and collection; previous search results are not reused across collection changes. See [the team workflow](../docs/collaboration.md).

## Version history and trash

Asset detail includes a paginated revision history, new-version upload, metadata inspection, original download and selection of ready content. Resource permissions control editing actions. Preview requests include the revision UUID so switching current content refreshes the displayed image. Personal trash is available from navigation; collection trash is linked for workspace owners/admins. Both restore the entire history, while permanent deletion requires explicit confirmation. See [the user workflow](../docs/versions.md).
