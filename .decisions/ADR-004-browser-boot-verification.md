# ADR-004: Browser boot verification uses the browse MCP, not Playwright

- Status: Accepted
- Date: 2026-12-05

## Context

ADR-001 named Playwright as the end-to-end test runner and pinned 1.65.2. No Playwright
configuration, spec, or fixture was ever committed. The Phase 0 gate (#16) found the dependency and
the end-to-end row in the command table naming a harness the repository does not have.

The agent environment provides the browse MCP, which drives the user's real browser: logins,
extensions, and open tabs are real, and the user can watch or take over a run. That capability is
enough to boot each client, load its routes, and inspect the rendered screen and its states, without a
committed browser-test harness that needs its own fixtures, selectors, device projects, and CI browser
installation.

The regression coverage that must stay automated and committed is the pytest integration suite in
`tests/api/`, the Flutter device flows, and each package's unit suite. Browser boot verification is a
gate check, not a test suite.

## Decision

Playwright is not the end-to-end harness. Browser boot verification is an agent-driven check through
the browse MCP:

- boot the stack with the commands in the root `AGENTS.md` Commands table;
- `navigate` to each client route, `snapshot` the page, and `screenshot` what renders;
- drive the flow under verification, using the page refs from the snapshot, and hand off any passkey,
  second factor, or payment confirmation to the user;
- verify each declared screen state at each declared device class and report what reads wrong.

The root `AGENTS.md` Stack and Commands rows and `tests/AGENTS.md` state this harness. No Playwright
configuration or spec is added. No workspace declares `@playwright/test`; it is removed from the root
manifest, and the lockfile keeps it only as an optional peer of Next.js. This supersedes the Playwright
entry in ADR-001's Tests row; the rest of ADR-001 stands.

## Consequences

- There is no committed cross-client browser suite to maintain, and `pnpm test` does not start a
  browser.
- Boot verification is not part of CI. It runs interactively in an agent session with a browser
  attached, and the phase gate reports the screens, states, and device classes it covered.
- A browser-only regression has no automatic check; the pytest integration suite and the unit suites
  must carry the behavior that can be asserted without a browser.
- Adding a scripted browser harness again, Playwright or otherwise, requires a superseding ADR and a
  real suite with specs, fixtures, and a CI browser install.
- The browse MCP is an agent tool, not a pinned package dependency; a change to the tool does not
  change the lockfile.
