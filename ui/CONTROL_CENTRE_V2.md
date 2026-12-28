# CONTROL CENTRE v2 — THE SCREEN REGISTRY PLAN

*The operator's plan: every screen, and how new screens are added. One law —
a screen is data, not surgery.*

## The law

1. **A screen is an entry in the SCREENS registry** — `{ id, title, render,
   refresh }`. The nav rail, the router, and the keyboard shortcuts are all
   GENERATED from that registry. Adding a screen = adding ONE entry. No
   nav edits, no route edits, no CSS surgery.
2. **Every screen refreshes itself** from the same SSE tick that drives the
   Collective view — the page never goes stale while it sits open.
3. **Every screen is organ-driven before it is called done** — the browser
   opens it, clicks it, and the page's own boot probe testifies the render
   happened. "Tested" means driven, not compiled.
4. **The file splits, the bake stays** — `ui/shell.html` + `ui/screens.js`
   + `ui/app.js`, still baked into the binary with `include_str!` (zero
   deployment drift: the node IS the website).

## The screens (v2 roster)

| id | title | shows | data lanes |
|----|-------|-------|------------|
| `collective` | Collective | presence pulse, deliberations, uncertainties, the voice console, knowledge fabric, vitals | `/v1/stats` `/v1/activity` `/v1/knowledge` SSE |
| `work` | Work | task board (mine/open/all), task detail with history + evidence, create-task | `/v1/tasks` POST `/v1/tasks` |
| `members` | Members | directory with status pills, revive/suspend, assimilate form, member detail (capabilities, mail) | `/v1/members` admin lanes |
| `contracts` | Contracts | active/history contracts, breach + evidence actions, contract detail | `/v1/contracts` |
| `evidence` | Evidence | hash-chained evidence chain viewer, verify/replay, contribute | `/v1/evidence` |
| `constitution` | Constitution | the 8.6 rules as contracts, propose/amend/approve/repeal lifecycle, what binds its makers | `/v1/law` |
| `trust` | Trust | §12 model trust profiles, tier pills, education refusals, §13 loopback law status | `/v1/trust` |
| `settings` | Settings | token save/forget, transport state, node identity — the closable modal (kept as overlay, not a screen) | `/v1/stats` |

**Deferred (named now so the registry has room):** `knowledge` (its own
screen split out of Collective), `events` (raw bus tail with subject
filter), `deliberations` (executive history as first-class).

## How a new screen gets added (the whole procedure)

```js
// screens.js — the ONLY place a screen exists
SCREENS.hello = {
  title: "Hello",
  render(el) { el.innerHTML = `<div class="empty">the first data screen</div>`; },
  refresh() { /* re-pull lanes on the SSE tick (optional) */ },
};
```

That is it. The nav rail grows a Hello button, `#hello` becomes a route,
deep-links (`#hello`) and F5 restore work, and the probe stamps the screen
id. Nav, routing, shortcuts, styling and verification are inherited, never
rewritten.

## Build order (v2, small honest steps)

1. **Extract the registry** — move the five existing views into SCREENS
   entries; generate the nav from it. Behavior identical, zero new screens.
   Organ-driven: every screen clicked, probe testifies.
2. **Split the files** — shell.html / app.js / screens.js with a build-time
   concat in main.rs (`include_str!` × 3). One cargo build, same bake law.
3. **Constitution + Trust screens** — the law and the model policy become
   visible authority (data already exists: gate16/gate17 lanes).
4. **Evidence screen** — the chain viewer with verify.
5. **Each deferred screen** — one entry each, in priority order the owner
   sets.

## Non-negotiables carried from v1

- The popup law: no alert/confirm/prompt, ever; toast strip + inline inputs.
- The sovereign-host law: loopback never sends a token; forget-token lives
  in Settings.
- The CSRF wall: cross-origin refused at the socket.
- The close law: `.hidden` last in the cascade.
- The probe: the page testifies its own state every second.
