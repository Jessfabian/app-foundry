# App Foundry — Design

*Working name. Date: 2026-12-23. Owner: Jess (GitHub: Jessfabian).*

## 1. Intent and the why

Jess builds desktop-style apps that are really local web apps: a Flask server
with HTML templates and plain CSS/JS, shown in a window without browser chrome.
Jess builds them with AI coding tools and **switches between tools** (Antigravity,
Cursor, Claude Code, Copilot, etc.).

The AI tools produce apps that don't hold together:

- Weird file names, a messy file tree, duplicated folders, stray files
  (seen in Jess's `CM` repo: `README copy.md`, `.DS_Store`, a whole
  `Illustration Validation/` copy nested inside, five unrelated CSS files).
- No source of truth for styles. The AI writes CSS inside whatever file it's
  in instead of with the shared CSS. Components look and behave differently on
  every page.
- The AI builds a tiny piece at a time with no awareness of the whole app.
- Visual and UX quality is poor and the AI claims it's fine: inconsistent
  spacing, misaligned and overlapping items, an edit button floating in the
  middle of the screen instead of neatly in a corner.
- It doesn't think features through: can this collapse, be resized, be
  filtered? (Examples only — there are many more such questions.)
- Result: heavy, fragile, mismatched spaghetti that breaks easily, and Jess
  has to point every problem out by hand.

**What Jess wants:** something that helps **from the very beginning of a
project** and **actually looks at the running app**, so problems are caught
by the system instead of by Jess.

## 2. Goals, non-goals, anti-goals

**Goals**

1. Start every new app from a clean, opinionated foundation: fixed folder
   layout, naming rules, one style system, a shared component library.
2. Give every AI tool the same whole-app context and rules, automatically,
   regardless of which tool Jess is using that day.
3. Force "think it through" product/UX thinking per screen and feature
   (collapse, resize, filter, empty states, action placement, and much more).
4. Verify by **measurement**, not by the AI's opinion: a `check` command that
   runs the app, screenshots it, and fails on concrete problems.
5. Add an **AI design reviewer** (Antigravity SDK + Gemini) that looks at the
   screenshots like a picky designer and reports taste/UX problems measurement
   can't catch.
6. The AI must run `check` and fix what it reports before claiming work is done.

**Non-goals (v1)**

- Migrating or cleaning existing apps (CM, Illustration Validation, etc.).
  The checker may happen to work on them, but v1 is about new projects.
- Front-end frameworks (React, Vue), bundlers, or npm build steps.
- Hosting/deployment.
- Packaging apps into signed installers (.app/.exe).

**Anti-goals (would be a failure even if it technically works)**

- Heavy or complicated: if the kit adds a build pipeline or lots of boilerplate
  Jess has to understand, it recreates the problem.
- A checker so noisy the AI (or Jess) learns to ignore it. Errors must be
  real; style nitpicks are warnings.
- Rules that only one AI tool reads.
- Generic "AI slop" design defaults. The base look should be calm, tidy,
  professional desktop-app UI.

## 3. Constraints

- Stack of the generated apps: Python 3.11+, Flask, Jinja templates, plain
  CSS (custom properties), plain JS (ES modules, no build step).
- Desktop window: optional `pywebview` launcher that opens the Flask app in a
  native window (on Windows this renders with Edge WebView2, i.e. Chromium).
  The app must also run as plain Flask in a browser (the checker relies on
  this).
- **Jess works mostly on Windows.** Everything (CLI, template, hooks, checker,
  reviewer) must work on Windows first: no bash-only scripts, use `pathlib`,
  Python-based git hooks, PowerShell-friendly instructions, CRLF-tolerant
  scanning. macOS and Linux must also work (Linux for CI and remote agents).
- Tool-agnostic: rules live in `AGENTS.md`; tool-specific files are thin
  pointers to it.
- The AI reviewer needs a `GEMINI_API_KEY`. Without it, `check` still works
  and says the review was skipped.

## 4. Approaches considered

| | Approach | Trade-off |
|---|---|---|
| A | **Starter kit + measuring checker**: template project, single style system, component library, `AGENTS.md` + pointers, UX checklist, `check` command that screenshots and measures | Most setup up front; the only option that doesn't rely on the AI behaving |
| B | Rules/checklists only | Quick, but the AI can skip steps and claim it's fine — today's problem |
| C | **Separate AI design reviewer** built with the Antigravity SDK, critiques screenshots with Gemini | Catches taste and UX problems; needs an API key and costs a little per run; doesn't set up projects |

**Jess picked A + C.** C is delivered as an extra stage of the same `check`
command, not a separate tool to remember.

## 5. The design

### 5.1 Shape: one installable tool + one template

A single **public** repo, `app-foundry` (new GitHub repo under Jessfabian),
containing:

- A Python CLI package `foundry`, installed with
  `pip install git+https://github.com/Jessfabian/app-foundry`.
  - `foundry new <app-name>` — creates a new project from the template.
  - `foundry check` — runs all checks in the current project.
  - `foundry check --review` — also runs the AI design reviewer.
  - `foundry screen <name>` — scaffolds a new screen the right way (route,
    template, optional page CSS/JS, entry in the app map).
  - `foundry update` — shows what changed in the kit's template since this
    project was created and offers to apply non-style changes (see below).
- The template the CLI copies.

**Who owns what (Jess decided: each app gets its own look).**

- **Copied once, owned by the app:** `tokens.css`, `base.css`, `layout.css`,
  `components.css`, component macros, `core/*.js`, `design-system.md`. Each
  app is free to change its palette, fonts, shape and component styling. The
  *rules* still apply inside each app: one tokens file, components only in
  `components.css`, no one-off styles. Each app has its own single source of
  truth.
- `foundry new` asks for (or accepts flags for) a starting look: a few
  preset themes (e.g. calm neutral, dark, warm) plus accent color, so apps
  differ from day one without hand-editing.
- **Kit-owned, refreshed by `foundry update`:** `AGENTS.md`, the pointer files,
  `ux-checklist.md`, git hook scripts. `foundry update` shows a diff and
  applies on confirm. It never touches the app-owned style files; for those
  it only lists new components or behaviors the kit added, so the app can
  adopt them on purpose.
- The checker lives in the installed package (updates via pip). `foundry.toml`
  records the `template_version` the project was created with. Checker rules
  that depend on newer template features (e.g. new `data-*` attributes) only
  apply when the project's template version supports them, so upgrading the
  checker never suddenly fails an older app. Each project pins the `foundry`
  version in `requirements-dev.txt`.

### 5.2 Project layout (what `foundry new` produces)

```
my-app/
  AGENTS.md                      # the rules — single source of truth for AI tools
  CLAUDE.md  GEMINI.md           # one-line pointers to AGENTS.md
  .cursor/rules/foundry.mdc      # pointer to AGENTS.md (alwaysApply)
  .github/copilot-instructions.md# pointer to AGENTS.md
  foundry.toml                   # checker config: port, pages, window sizes, rule toggles
  README.md
  requirements.txt  requirements-dev.txt
  run.py                         # starts Flask (browser)
  desktop.py                     # opens the app in a pywebview window
  docs/
    app-map.md                   # the whole app: screens, features, data, decisions
    design-system.md             # tokens + components, with usage rules
    ux-checklist.md              # the "think it through" checklist
  app/
    __init__.py                  # create_app()
    routes/<screen>.py           # one Flask blueprint per screen/area
    services/<thing>.py          # logic and data access, no Flask imports
    templates/
      base.html                  # app shell: header, sidebar, content, toasts
      components/*.html          # Jinja macros: button, card, table, panel, modal…
      pages/<screen>.html
    static/
      css/
        tokens.css               # ONLY place for colors, spacing, type, radii, shadows, z-index
        base.css                 # reset + element defaults
        layout.css               # app shell, grid, stack/cluster utilities
        components.css           # all shared component styles
        pages/<screen>.css       # optional, small, layout-only, tokens-only
      js/
        core/*.js                # shared behaviors: collapse, resize, filter, sort, modal, toast, persist
        pages/<screen>.js
  tests/                         # pytest for services and routes
```

**Naming rules:** folders and static/template files in `kebab-case`; Python
modules `snake_case`; screen names identical across route, template, CSS, JS
(`orders-list` → `routes/orders_list.py`, `pages/orders-list.html`,
`css/pages/orders-list.css`). No spaces, no "copy", "new", "final", "v2",
"test2" in file names. Junk files (`.DS_Store`, `Thumbs.db`) are gitignored.

### 5.3 Style system (single source of truth)

- `tokens.css` defines CSS custom properties: color palette (semantic names:
  `--color-surface`, `--color-text-muted`, `--color-accent`, `--color-danger`…),
  a spacing scale (4px base: `--space-1`…`--space-8`), type scale, radii,
  shadows, z-index layers, and light/dark themes.
- Every other CSS file may only use tokens for color, spacing, font size,
  radius, shadow and z-index. Raw hex/rgb/hsl values and raw px spacing
  outside `tokens.css` are errors.
- No inline `style=` attributes, no `<style>` blocks in templates, no
  `!important` (warning), no `element.style.x =` for visual styling in JS
  (warning; allowed for measured sizes like resize widths).
- Component CSS lives only in `components.css`. Page CSS may arrange
  components but not restyle them.

### 5.4 Component library

Jinja macros + matching CSS + optional `core/*.js` behavior. Starter set:
app shell (header, sidebar, content area), page header (title + actions slot,
actions top-right), button (primary/secondary/ghost/danger, sizes, icon),
icon button, card, panel (collapsible, remembers state), split pane
(resizable, remembers size), data table (sort, filter/search, empty state,
row actions at row end, sticky header, handles 0/1/1000 rows), toolbar,
form fields (input, select, textarea, checkbox, toggle, with label/help/error),
modal/dialog, confirm dialog for destructive actions, toast/notification,
tabs, badge, empty state, loading/skeleton, error state.

Components carry `data-component="<name>"` (and behavior attributes like
`data-collapsible`, `data-resizable`, `data-filterable`) so the checker can
find and exercise them.

The default look is calm, tidy, professional desktop UI; the builder picks
the exact palette and type, and documents it in `design-system.md`.

### 5.5 AGENTS.md (the rules every AI reads)

Short and direct. Must cover:

1. **Read first:** `docs/app-map.md`, `docs/design-system.md`,
   `docs/ux-checklist.md` before any change.
2. **Whole-app thinking:** before building or changing a screen/feature, update
   its entry in `app-map.md` (purpose, data, actions, states, answers to the
   UX checklist). Reuse existing components; propose a new component in
   `components.css` + `components/` instead of one-off styling.
3. **Where things go** (layout + naming rules from 5.2) and the style rules
   from 5.3.
4. Use `foundry screen <name>` to add screens.
5. **Done means checked:** run `foundry check` (and `--review` when a key is
   available), fix every error, address or justify warnings, and report the
   result. Never claim it looks fine without running it.

### 5.6 UX checklist ("think it through")

A living checklist in `docs/ux-checklist.md`, answered per screen in
`app-map.md`. Starter categories:

- **Data volume:** 0, 1, typical, 1000+ items; long text; missing values.
- **States:** empty, loading, error, success, disabled, offline (server down).
- **Layout control:** collapse, expand, resize panes, remember choices,
  window sizes from minimum (1024×700) to large (1920×1080+).
- **Finding things:** filter, search, sort, group, pagination or virtual scroll.
- **Action placement:** page actions top-right of page header; item actions at
  row/card end; destructive actions separated, red, and confirmed; primary
  action obvious; nothing floating mid-content.
- **Workflow:** what's the user's next step after each action; undo; unsaved
  changes warning; keyboard shortcuts for frequent actions; focus order.
- **Consistency:** same thing looks and works the same everywhere.
- **Feedback:** every action confirms (toast, inline) or explains failure.
- **Accessibility basics:** labels, contrast, focus visible, hit targets.

### 5.7 `foundry check` — measuring checker

Stages, in order. Each produces errors (fail) or warnings (report only).
`foundry check --fast` runs stages 1–2 only (seconds, no browser).

1. **Structure & naming:** files in allowed folders, naming rules, junk files,
   duplicate/copy folders, pointer files present and pointing at AGENTS.md.
2. **Code rules (static scan):** inline styles, `<style>` blocks, raw colors or
   spacing outside tokens, `!important`, component styling outside
   `components.css`, unused CSS files, page CSS restyling components.
3. **Visual (runs the app):** start Flask on a free port in *check mode* (see
   5.7.1), open each configured page **and each configured state** (5.7.2)
   with Playwright at each configured window size, screenshot each.
   **Engines:** Chromium by default (matches the Windows desktop window,
   which uses Edge WebView2). WebKit can be enabled in `foundry.toml` for apps
   that also run on macOS. Measure:
   - overlapping visible elements (interactive elements and sibling blocks);
   - content overflowing its container / horizontal scrollbars / clipped text;
   - computed spacing (margin, padding, gap) not on the spacing scale;
   - sibling elements that are nearly but not exactly aligned (off by 1–6px);
   - action placement: page-header actions inside the header's right side;
     buttons not inside a known container (header, toolbar, row, card footer,
     form, modal) flagged as "floating";
   - hit targets too small; text contrast below threshold;
   - console errors and failed network requests.
4. **Behavior (exercises components):** for each `data-collapsible` panel,
   collapse and expand it; for `data-resizable`, drag and confirm size change
   and persistence after reload; for `data-filterable` tables, type into the
   filter and confirm rows change; open/close modals with Escape. Tables with
   more than a configured row count and no filter → warning.
5. **AI design review (`--review`, option C):** see 5.8.

#### 5.7.1 Data: SQLite + test data scenarios

- Apps store data in **SQLite** (one local file in an app data folder, via
  the standard library `sqlite3`; no ORM required). Services own all data
  access.
- The template defines a small contract: `app/seed.py` exposes named
  scenarios — at least `empty`, `one`, `many` (1,000+ rows) and `messy` (long
  text, missing values, odd characters). Each scenario fills a fresh
  temporary database.
- In check mode (`FOUNDRY_CHECK=1`, `FOUNDRY_SCENARIO=<name>`), the app uses a
  throwaway database seeded with that scenario. The visual stage runs each
  page under each scenario listed in `foundry.toml` (default: all four), so
  "handles 0 / 1 / 1000 / messy" is actually verified.
- `foundry screen <name>` adds a stub to each scenario so new screens get
  test data from the start; the AGENTS.md rules require keeping it filled.

#### 5.7.2 States behind interactions

- `foundry.toml` can list extra **states** per page as short step lists
  (`click`, `fill`, `press`, `select` on a CSS selector, then screenshot), e.g.
  "open the new-item modal", "select first row", "submit empty form".
- Components that declare `data-component="modal"` etc. are auto-opened by
  the checker without config; config is for app-specific flows.
- AGENTS.md requires adding a state entry when building any modal, detail
  pane, or error path, and `app-map.md` lists each screen's states.

#### 5.7.3 Making sure the checks actually run (tool-agnostic)

- `foundry new` runs `git init` and installs a **pre-commit hook** (Python
  script, works on Windows/macOS/Linux) that runs `foundry check --fast` and
  blocks commits that break structure or style rules, regardless of which AI
  tool (or human) made them.
- The template includes a **GitHub Actions workflow** running the full
  `foundry check` (Chromium, Linux) on push, so problems show up on GitHub
  even if something skipped the local checks.
- Optional per-tool "before you finish" hooks, where a tool supports them
  (e.g. Claude Code Stop hook, Antigravity hooks), all calling the same
  `foundry check` command. They are thin wrappers; the rules themselves still
  live only in `AGENTS.md`.

**Output:** a human- and AI-readable report at `.foundry/report.md` (plus
`report.json`) listing each finding with page, scenario/state, window size,
element selector, what's wrong, and how to fix it, plus screenshots in
`.foundry/screenshots/` (annotated with boxes around problem elements).
Exit code non-zero if any errors. `.foundry/` is gitignored.

### 5.8 AI design reviewer (option C)

- Built with the **Google Antigravity Python SDK** (`google-antigravity`),
  using a hosted Gemini model via `GEMINI_API_KEY` (read from the environment
  or a gitignored `.env`).
- Inputs: the screenshots from stage 3, `app-map.md`, `design-system.md`,
  `ux-checklist.md`, and the measured findings (so it doesn't repeat them).
- Persona: a demanding senior product designer reviewing a desktop app.
- Output: structured findings (Pydantic schema): page, severity
  (error/warning/idea), area of the screenshot, issue, why it matters,
  suggested fix. Merged into the same report under "Design review".
- Review findings are warnings by default (AI judgment shouldn't hard-fail a
  build); configurable in `foundry.toml`.
- Cost guard: token budget per run via SDK budget limits; skipped with a
  clear message when no key is set. Not run in the pre-commit hook.

### 5.9 Example app

The template ships with a small but real example screen set (e.g. a list
screen with a filterable table and a detail split pane with a collapsible
panel, a modal, and seed scenarios) that passes `foundry check` cleanly, so
Jess and the AI can see the patterns in use. `foundry new --blank` omits it.

## 6. Left to the builder

- Exact palette, fonts, and the preset themes (within "calm, tidy,
  professional").
- Exact thresholds (alignment tolerance, contrast, row-count limits) — sensible
  defaults, configurable in `foundry.toml`.
- Which Gemini model to use (verify against the SDK docs; don't guess IDs).
- Internal structure of the `foundry` package and its tests.
- How screenshots are annotated.
- The exact step syntax for states in `foundry.toml` (keep it tiny).

## 7. Calls made by the assistant (for Jess to check)

- Delivered as a pip-installable `foundry` CLI + a template in one public repo.
- SQLite for app data, with seeded test scenarios for the checker.
- Pre-commit hook + GitHub Actions + optional per-tool hooks to enforce checks.
- Chromium as the default checker engine (matches Windows WebView2); WebKit
  optional.
- Checker also covers states behind clicks (modals, selections, errors).
- Kit-owned files (`AGENTS.md`, checklist, hooks) refresh via `foundry update`;
  style files stay owned by each app.
- AI review findings are warnings, not hard failures, by default.

## 8. Addendum (approved 2026-12-23): live example

- `foundry export --out <dir> [--base-path /repo-name/] [--scenario many]`
  renders every page of an app to static HTML (data baked in) plus its static
  files, so it can be hosted on GitHub Pages or any static host.
- All UI behaviors (collapse, resize, filter, sort, modal, toasts) are plain
  JS and work in the static export. Actions that need the server (create,
  edit, delete) show a "Demo — changes aren't saved" toast; a small demo
  banner marks the page as a live example.
- The `app-foundry` repo publishes the example app this way to GitHub Pages
  (`https://jessfabian.github.io/app-foundry/`) via a GitHub Actions workflow.
