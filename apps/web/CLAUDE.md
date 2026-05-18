# apps/web — frontend rules

Vite + React 19 + TypeScript + TanStack Query + TanStack Router + MUI Joy. Runs on `:5173` and proxies `/api` → `http://localhost:8000`.

## Routing

File-based via TanStack Router. To add a page: drop a file under `src/routes/`. The Vite plugin (`@tanstack/router-plugin`) regenerates `src/routeTree.gen.ts` on save — **don't edit it by hand**.

- `src/routes/__root.tsx` — layout shell (nav, `<Outlet />`).
- `src/routes/index.tsx` — `/`.
- `src/routes/<name>.tsx` — `/<name>`. Use `createFileRoute('/<name>')`.

## Data fetching

Everything goes through [src/lib/api.ts](src/lib/api.ts) — a hand-written fetcher + thin React Query wrappers + shared response types. Don't write raw `fetch` in components.

Queries (GET):

```ts
import { useApi, type Source, type RawRecord } from '../lib/api'

const { data, isLoading } = useApi<Source[]>(['raw-sources'], '/raw/sources')

// with query params:
const { data } = useApi<RawRecord[]>(
  ['raw', source],
  '/raw',
  { params: { source, limit: 50 } },
)
```

Mutations (POST/PUT/PATCH/DELETE):

```ts
import { useApiMutation, type StartRunResponse } from '../lib/api'

const startRun = useApiMutation<{ kind: string; input: unknown }, StartRunResponse>('/runs')
startRun.mutate({ kind: 'llm_call', input: { ... } })
```

For path params, pass a builder fn: `useApiMutation<{ id: number }, void>((v) => \`/things/\${v.id}\`, { method: 'DELETE' })`.

When you add a new endpoint server-side, add its response type to `lib/api.ts` (or pass `Record<string, unknown>` for one-off shapes). Errors surface as `ApiError` with `.status` and `.message`.

## Styling

MUI Joy. The app is wrapped in `<CssVarsProvider>` + `<CssBaseline>` in [src/main.tsx](src/main.tsx). Use Joy components and the `sx` prop:

- Layout: `<Box>`, `<Stack>`, `<Container>`, `<Sheet>` (Joy's surface primitive — use for nav bars, cards, panels)
- Typography: `<Typography level="h2" | "title-md" | "body-sm" | "body-xs" | ...>`. Use `textColor="text.secondary"` / `"text.tertiary"` for muted copy.
- Forms: `<Input>`, `<Textarea>`, `<Button>` (variants: `solid` / `soft` / `outlined` / `plain`; colors: `primary` / `neutral` / `danger`)
- Lists & tables: `<List>` + `<ListItem>` (optional `<ListItemButton>` for clickable), `<Table size="sm" hoverRow stickyHeader>`
- Routing links: `<Link component={RouterLink} to="...">` — pair Joy `Link` with TanStack `Link` via the `component` prop

Spacing tokens are in 8px units: `spacing={2}` = 16px; `sx={{ p: 1.5 }}` = 12px. Border tokens: `borderRadius: 'sm' | 'md' | 'lg'`. Color tokens: `'neutral.softBg'`, `'neutral.outlinedBorder'`, `'background.body'`, `'background.surface'`, etc.

Avoid raw HTML elements with style props — pick a Joy component or use `<Box>` with `sx`. No CSS modules, no other styling systems.

## SSE / live progress

Use the `useRunStream(runId)` hook from [src/lib/api.ts](src/lib/api.ts). Don't reach for `EventSource` directly. Pattern:

1. `startRun.mutate(...)` returns `{ run_id }` in `onSuccess`.
2. Store `run_id` in local state.
3. Pass to `useRunStream`, render `events` + `terminal`:

```ts
const { events, done, error, terminal } = useRunStream(runId)
```

`events` is the full progress event list. `terminal` holds the final `done` or `error` event. `done`/`error` are booleans/strings for convenience.

## Vite proxy

`vite.config.ts` proxies `/api` to `localhost:8000`. `apiFetch` prepends `/api/v1` to every path you pass it, so call sites use `/raw/sources`, not `/api/v1/raw/sources`.

## TypeScript

Strict mode is on. Don't disable per-file. If a response shape changes server-side, update the type in `lib/api.ts` rather than casting at the call site.
