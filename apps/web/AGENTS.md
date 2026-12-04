# apps/web

This file is authoritative for work in this directory and its subdirectories. Root
`AGENTS.md` is the coordinator's manual: read it for repository-wide workflow, dispatch,
and verification gates.

## Scope

`apps/web/` and everything beneath it. This is the Next.js owner web client and the one-off recipient
consent surface: the screens in `docs/Umbra/screens.md` whose `Interfaces` include Web and whose routes
are not under `/admin`, rendered at desktop and responsive widths. The `/admin` screens belong to
`apps/admin`; never add an admin route here.

Read before composing: the screen document for the route in `docs/Umbra/screens/`, plus
`docs/Umbra/user-flow.md`, `docs/Umbra/branding.md`, the feature document in `docs/Umbra/features/` that
the screen names, `docs/Umbra/analytics.md`, `docs/Umbra/nfr.md`, and `docs/Umbra/architecture.md` for
the client-server boundary. The issue's `Own` paths are binding; everything outside `Own` is read-only.

## Structure

Greenfield Next.js App Router application. Each path is created by the first task that owns it; do not
pre-create empty scaffolding.

```
apps/web/
  app/
    layout.tsx          root document: lang, theme class, font variables, telemetry provider
    (public)/           signed-out routes; no app shell
    (onboarding)/       authenticated routes that run before the app shell
    (owner)/            authenticated routes inside the app shell
    (consent)/          recipient invitation and consent; minimal chrome
    api/                route handlers for OAuth callbacks and webhooks only
  components/
    primitives/         token-bound controls shared across screens
  lib/
    api/                contract client wiring and typed failure mapping
    actions/            server actions
    auth/               session cookie and redirect helpers
    telemetry/          shared telemetry client wiring
  styles/
    theme.css           the only Tailwind @theme bridge to generated tokens
    globals.css         reset and base layer
  messages/             locale message catalogs
  public/               brand mark, favicon, and static assets the ledger lists
  tests/
    unit/               Vitest
    e2e/                Playwright
  middleware.ts         signed-out gate and return-path redirect
```

- A route folder uses the exact path `docs/Umbra/screens.md` assigns; a route with no row there does not
  exist. A route group never appears in the URL.
- Each route's `page.tsx` is the screen composition. A screen-private component or block stays in that
  route's `_components/` folder; a route provides `layout.tsx` only for chrome its route group shares,
  and `loading.tsx` or `error.tsx` only where the screen document declares the state the file renders.
- A control reused by two screens goes in `components/primitives/`; a block used by one screen stays in
  the route's `_components/` folder.
- The root layout loads the three type families with `next/font` and sets the theme class on `<html>`
  before first paint, so a dark-mode user never sees a light flash.
- `lib/actions/` holds every mutation. `app/api/` holds a route handler only for an OAuth callback,
  webhook, or response a server action cannot produce.
- `public/` holds only files `.assets/ASSETS.md` names; the mark and favicon paths come from that ledger.
- The recipient consent route is the route the invite link opens. It completes for a signed-out visitor
  without the owner shell and without an install.
- Tests live under `tests/`; nothing under `app/` is a test file.

## Task rules

- Work only inside the issue's `Own` paths; everything outside `Own` is read-only.
- Code tasks never write under `docs/`. A doc gap becomes a `doc-gap` issue.
- Commit only your owned paths. Conventional Commits linking spec and issue: cite the anchor the specification map defines, and `Fixes #<n>`. Never `git add -A`.
- Branch from `main` with `<class>/<issue-number>-<slug>` (e.g. `implement/12-feat-001-auth`), open a PR, never push to `main`.
- In code and tests, cite the durable anchors the specification map defines (`FEAT-###, NFR-###, EVT-###, R-###, Flow #, Screen #, schema entity names`), or `C-###`. Commits and PRs link the spec and the GitHub issue.
- Implement all states, schemas, and events assigned to your area; never leave stubbed states or skip declared non-happy paths.
- Never log or commit secrets, tokens, or unmasked identity; credentials live in the secret store.
- Document code inline with docstrings and comments on non-obvious logic; skip trivial comments. Never create ad-hoc markdown documentation files.
- Write lean unit tests for the behavior your issue names.
- If a contract is wrong or incomplete, report a change request; never deviate.
- Execute strictly against the assigned issue contract. Never modify files outside your owned paths. If feedback or findings uncover defects outside your scope, report back to the coordinator for triage rather than performing out-of-scope edits.
- Do not reinvent the wheel: prefer established, battle-tested ecosystem packages over bespoke implementations. Research standard libraries and agree with the user before adding or changing external dependencies.
- Check the harness for capabilities that fit the task — installed skills, MCP servers, and tools — and use the ones that apply. They add capability and never replace these rules; when none applies, proceed from them.
- Packages and dependencies belong strictly in this area's coordinating manifest, never in `AGENTS.md`.
- If blocked, state the assumption or ask for clarification before proceeding.
- When a fact resists you, verify it with evidence before falling back on recall.
- User-facing copy reads as human-written.

## Discipline

### Server boundary and session

- Server Components are the default. Add `"use client"` only to a leaf that needs state, effects, event
  handlers, or a browser API; never to a route's `page.tsx` or a group layout.
- The browser never calls the API gateway. Server Components, server actions, and route handlers call it
  through the generated contract client and attach the bearer token read from the session cookie on the
  server.
- The session cookie is `HttpOnly` and `Secure` and is set and cleared only by server code. Access and
  refresh tokens never reach client JavaScript, props passed to a client component, `localStorage`,
  `sessionStorage`, or a JavaScript-readable cookie.
- A request that reads the session is personal. Never place its response in a shared cache; revalidate
  the affected path or tag after a mutation and never set `force-cache` on a user-scoped request.
- Read server secrets only in a `server-only` module. Expose a `NEXT_PUBLIC_` value only when the value
  is already public. Never log a token, cookie, email, display name, or message body; log the
  `correlation_id`.
- Middleware enforces the signed-out gate; the server enforces authorization on every request. Hidden
  UI is never the access check.
- TypeScript is strict. No `any`, no non-null assertion or cast used to silence a contract mismatch.

### Contract and data

- The generated contract client is the only way to call the gateway. Never hand-write a request shape,
  response type, or endpoint URL in a component.
- Map the contract's typed failures to the screen's declared error, submitting, and offline treatments;
  never surface a provider message or stack trace.
- A server action validates the session and the payload before the write, whatever the client checked,
  and returns a typed result the caller maps to a state.
- Unit and end-to-end tests stub the contract client at its module boundary; no test calls a live
  gateway.

### Telemetry

- Emit each declared event through the shared telemetry client from `packages/core` where the analytics
  trigger names it, and cite `EVT-###` at the call site.
- Suppress product events until the owner accepts the privacy notice, and fire none from the age gate or
  the invite page. No payload carries a name, email, message body, memory content, or token.
- Every client error reports its route and `correlation_id` through the same client.

### Composition and craft

**Token and theme fidelity.** `styles/theme.css` maps every generated token to a Tailwind `@theme`
entry and is the only file where a token becomes a utility or a CSS variable. Components use the
semantic utilities that bridge exposes. Never use a Tailwind arbitrary value, an inline `style` for
colour, spacing, type, radius, or shadow, or import a palette constant into a screen. Render every
screen in light and dark; in dark mode an elevated surface keeps its border token and never relies on
shadow alone. A missing token is reported to the coordinator, never approximated at the call site.

**Composition and screen focus.** Read the screen document's Purpose, Visual Focus, Components, and
States before writing JSX. The Components table is a requirements list, not a layout order. The
declared Visual Focus occupies the first view at every device class: one dominant element, everything
else quieter. Use the layout posture the design system declares for each device class; the group
layout owns the shell, and a page never re-creates navigation the shell provides. A container that
stretches an element to fill leftover space is a defect.

**Design direction and craft.** Read Design Character before composing; take the qualities it asks for
and refuse the ones it rules out. The web shell must not read as a corporate dashboard. Motion is a
short fade or a small translation, never a bounce, spring, overshoot, or parallax, and every transition
honors reduced motion. Reach for a shade step or the elevation token before adding a border, and never
nest a card inside a card. Headings use the type tokens; never imitate a heading with size on a `div`.
Every user-facing string comes from `messages/` for the active locale, with no concatenated sentences
and room for the text expansion the design system declares.

**Every state composed.** The screen document's States table is the checklist. Compose loading, empty,
error, submitting, and offline, plus every screen-specific row it declares, such as validation,
denied, expired, or read-only. Loading is a skeleton in the shape of the final layout, not a spinner on
an empty canvas. Empty uses the shared empty-state asset and the action the screen names. Error is
inline beside the failed region with a retry and leaves the rest of the screen usable. Submitting
disables the controls, shows progress, and blocks a second submission. Stream a slow region behind
`Suspense` with the screen's skeleton as its fallback instead of blocking the whole route. Offline,
driven by the browser's connection state, shows the content the screen declares and disables writes
with the reason; never present stale data as current.
`loading.tsx` and `error.tsx` are route-level fallbacks only, never a substitute for a state the screen
composes.

**Platform craft and accessibility.** Semantic HTML first: `button` for an action, `Link` for
navigation, `form` for submission, `dialog` for a modal, one `main` per page, headings in order. Never
attach a click handler to a `div`. Every interactive element is reachable and operable by keyboard with
the focus-ring token visible; focus moves into a dialog on open and returns to the opener on close.
Meet WCAG 2.2 AA contrast, the level `docs/Umbra/nfr.md` sets, and the minimum target size the design
system declares for the input class; colour never carries meaning alone. `aria-live` announces new
shadow messages and approval results, every image carries alt text, every input has a label, and an
error is tied to its field with `aria-describedby`. Respect `prefers-reduced-motion` and the user's
theme.

**Navigation and lifecycle.** Follow the navigation map: a drill-down pushes a route, a tab switch
selects without stacking history, return-to-landing resets, and the scope that opened a modal dismisses
it. Use `Link` for navigation and `useRouter` only after a mutation resolves; never use
`window.location` for an in-app route. A signed-out deep link redirects to welcome and returns to the
requested route after sign-in; an expired session re-authenticates without discarding the screen's
state. After a successful action, revalidate the affected path or tag, then navigate; an optimistic
update stays pending until the server confirms it. Cancel subscriptions, intervals, observers, and
in-flight requests in effect cleanup.

**Look at the rendered result.** Run the app and view every declared state of every screen at the
mobile, tablet, and desktop widths and in both themes, signed in and signed out where the screen allows
it. Judge each render against the screen's Visual Focus and the design direction; fix hierarchy,
spacing, contrast, overflow, and broken layout, then look again. A green build, a passing test, and a
clean lint are the floor; a state seen only in code is not verified.

## Checks

Run from the repository root.

| Purpose | Command |
|---|---|
| Install | `pnpm install` |
| Dev | `pnpm --filter @umbra/web dev` |
| Build | `pnpm --filter @umbra/web build` |
| Test | `pnpm --filter @umbra/web test` |
| Lint | `pnpm --filter @umbra/web lint` |

## Definition of Done

- All unit tests in this directory pass.
- Checks run cleanly with no unresolved stubs or TODOs.
- Every declared state was rendered and viewed at each declared device class; the screen's declared focus owns the first view; the result reads the design direction the map names.

## Report

- Report the issue number, the files changed, and the commands run with their results.
