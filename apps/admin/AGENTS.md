# apps/admin

This file is authoritative for work in this directory and its subdirectories. Root
`AGENTS.md` is the coordinator's manual: read it for repository-wide workflow, dispatch,
and verification gates.

## Scope

The Umbra admin console: the web-only, staff-only Trust and Safety and Support client that renders the
case queue, case detail, suspension and hold controls, and audit search, served at the `/admin` routes
`screens.md` declares. The issue's `Own` paths are binding; everything outside `Own` is read-only.

## Structure

Next.js App Router. Route groups set the layout boundary without changing the URL; the `admin` segment
produces the declared `/admin` prefix.

```
app/
  layout.tsx                    root document, theme class, font loading
  admin/
    (auth)/
      layout.tsx                unauthenticated shell: wordmark, no navigation
      sign-in/page.tsx          /admin/sign-in
    (console)/
      layout.tsx                staff shell: session, second factor, role guard, nav, staff banner
      page.tsx                  /admin
      reports/[caseId]/page.tsx /admin/reports/:caseId
      audit/page.tsx            /admin/audit
  actions/
    sign-in.ts                  beginSignIn, verifySecondFactor, resendCode
    cases.ts                    suspendShadow, clearHold, reopenCase
    audit.ts                    exportAudit
components/
  console/                      nav bar, staff banner, role-boundary notice
  queue/                        severity filter, case row, metrics cards
  case/                         summary, transcript, account panel, suspend dialog
  audit/                        filter bar, audit row, export control
  ui/                           token-bound primitives: button, field, table, dialog, alert,
                                skeleton, empty state, badge
lib/
  server/session.ts             read and verify the session cookie, second-factor claim, expiry
  server/authorize.ts           the single role-to-capability table and the scope derivation
  server/audit.ts               append-only audit writer
  server/admin-api.ts           typed admin API client; server only
  server/redact.ts              key filter for logs and telemetry
  telemetry.ts                  allowlisted event dispatch
styles/
  globals.css                   Tailwind entry and the token bridge
tests/
  unit/                         Vitest: authorize, scope, audit gate, redaction, reason rules
  e2e/                          Playwright: Flow 6, plus each screen's state coverage
```

- Add an admin screen by creating its segment folder with a `page.tsx` under `app/admin/(console)/`;
  register the screen in `screens.md` first and report a doc gap when it is absent. A route the
  specification does not declare is not built.
- Server components are the default. `"use client"` sits on the leaf that needs state — a filter
  control, a dialog, a form — and that leaf receives already-authorized, already-projected data. No
  client component fetches case, thread, or audit data itself.
- Every privileged write is a server action under `app/actions/`. No route handler performs one.
- `lib/server/admin-api.ts` is the only path to the API gateway: one exported function per operation,
  typed from `.contracts/schemas/`, adding the session bearer and a correlation identifier to every
  call.
- `lib/server/authorize.ts` is the only place a role is compared to a capability. The console layout
  resolves the capability set once and passes it down; components ask `can('suspend_shadow')`, never
  `role === ...`.
- A component used by one screen stays in that screen's folder under `components/`; the second use
  moves it to `components/ui/`.
- Read the entity schema in `.contracts/schemas/` for every entity a screen renders. An issue citing a
  `C-###` contract conforms to that file exactly.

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
- Packages and dependencies belong strictly in this area's manifest (package.json), never in `AGENTS.md`.
- If blocked, state the assumption or ask for clarification before proceeding.
- When a fact resists you, verify it with evidence before falling back on recall.
- User-facing copy reads as human-written.

## Discipline

**Authorization is server-side on every request.** Every page, layout, server action, and data read
resolves the staff session and calls `lib/server/authorize.ts` before touching case data;
`middleware.ts` may redirect an anonymous visitor for latency but is never the gate. A server action
re-derives the actor, role, region, and capability from the session and ignores any role, scope, region,
or actor id in the submitted form.

**The second factor is a session precondition, not a step.** `(console)/layout.tsx` renders only for a
session carrying the second-factor claim and an unexpired admin session; anything else redirects to
sign-in with the requested route preserved. Sign-in keeps the email step and the code step in one page
state machine, and an unknown address, a wrong code, and a missing staff role all return the same denied
state. The resend cooldown is enforced by the server and rendered from its remaining time; the client
never counts its own.

**Support reads, nobody impersonates.** The console has no write path to message content, no
send-as-shadow, and no session takeover; a component that would add one is rejected. A Support-role view
renders the staff banner from the session's role and omits each control the role cannot execute, stating
the role boundary once instead of rendering a disabled button.

**Case scope comes from the session, never from the request.** The server applies the caller's role and
region to every case, thread, account, and audit query before it runs. A case id outside that scope
resolves as the declared not-found state, so the response never confirms that the case exists. Filters,
sort, and cursor are URL search params read on the server, so a filtered queue or audit view reproduces
from a link. Queue age is computed on the server against request time, never from a client clock.

**Reason, then audit, then effect.** Every privileged action runs through one server action ordered:
validate a non-empty reason, append the audit entry synchronously with actor, role, target, action,
reason, and time from the `AuditEvent` schema, then apply the mutation. An audit write that fails or
times out returns a typed failure, leaves the entity unchanged, and renders the declared error state; it
is never queued, retried in the background, or written by the client. `lib/server/audit.ts` exposes
append only — this app has no update, delete, or upsert path for an audit entry.

**One decision per case version.** A case action carries the case status it rendered from. The server
re-reads the case in the same transaction and refuses the write when that status has moved, returning a
conflict the page renders as the existing decision with a reopen action. The stale action is never
applied.

**An expired session discards the in-flight action.** A 401 from the admin API sends the request to
re-authentication and drops the action; after sign-in the staff member lands back on the case with
nothing applied and must act again.

**Sensitive text stays out of telemetry and logs.** Message bodies, case detail, case notes, and audit
reasons never enter analytics payloads, client error reports, or application logs. Telemetry carries
entity ids, enumerations, counts, and durations only; `lib/telemetry.ts` drops any property outside its
allowlist, and `lib/server/redact.ts` strips the body, detail, note, and reason keys before the logger
writes. Export and audit views are marked `private, no-store`; no authenticated page or action result is
cached by a shared cache.

**Token and theme fidelity.** Build through the Tailwind theme bridge generated from `@umbra/design`;
every colour, space, type, radius, shadow, and motion value resolves to a token, and both modes come from
the same token names. A raw hex, pixel, or shadow value at a call site, or an `!important` override of a
token, fails review. A missing token is reported against `branding.md`, never inlined and never guessed.

**Composition and screen focus.** The screen file states components and states, not a layout. Compose so
the declared `Visual Focus` owns the first view — the staff sign-in form, the oldest high-severity case,
the reported message with its disclosure label, the most recent enforcement action — and keep the
navigation, filters, metrics, and secondary controls quieter than it. Stacking the Components table in
order is not the screen.

**Design direction and craft.** This console must read as a quiet staff tool, not a corporate dashboard:
one dominant element per screen, elevation from the shadow scale instead of stacked borders, density from
the spacing scale instead of shrunken type, and no table, card, or column stretched to fill the viewport.
Monospace is reserved for identifiers, timestamps, and metadata. Motion is a short fade or a small
translation with no bounce, and it respects `prefers-reduced-motion`.

**Every state is composed.** Each screen implements every state its screen file declares — default,
loading, empty, second factor, denied, error, resolved, no-match, large export — with a designed
treatment: skeletons matching the final row and card geometry, an empty state with the action the screen
declares, an error with retry, and a resolved case that reads as read-only with its resolution time. The
large-export notice is driven by a server count, not by the rows already on the page.

**Keyboard, focus, and contrast.** The console is operated by keyboard and pointer: a visible focus ring
from the token set, a focus trap in the suspension dialog that returns focus to its trigger on close, tab
order following reading order through queue, case, and audit tables, sortable headers that announce their
state, and `aria-live` on the action result and the audit confirmation. Risk severity, status, and role
boundaries carry a label or icon as well as colour, and both modes meet the declared contrast target.

**Navigation and lifecycle.** Queue to case pushes, audit opens from the queue or the case, and back
returns to the filtered queue with its search params intact. A dialog is dismissed by the scope that
opened it. After a privileged action, revalidate the audit route so the entry is visible within the
period the feature declares; abort in-flight requests and clear polling timers when the route changes or
the component unmounts.

**Look at the rendered result.** Build and run the console, then view every declared state at tablet and
desktop widths in both modes. Fix what reads weak — hierarchy, spacing, contrast, overflow, a case row
that hides its age, a banner that competes with the focus — and look again. A green suite is the floor.

## Checks

| Purpose | Command |
|---|---|
| Install dependencies | `pnpm install` |
| Build design tokens (prerequisite for dev and build) | `pnpm --filter @umbra/design build` |
| Dev server | `pnpm --filter @umbra/admin dev` |
| Production build | `pnpm --filter @umbra/admin build` |
| Unit tests | `pnpm --filter @umbra/admin test` |
| Lint | `pnpm --filter @umbra/admin lint` |

## Definition of Done

- All unit tests in this directory pass.
- Checks run cleanly with no unresolved stubs or TODOs.
- Every declared state was rendered and viewed at each declared device class; the screen's declared focus owns the first view; the result reads the design direction the map names.

## Report

- Report the issue number, the files changed, and the commands run with their results.
