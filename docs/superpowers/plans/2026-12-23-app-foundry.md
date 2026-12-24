# App Foundry Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build `app-foundry`: a pip-installable `foundry` CLI that creates clean Flask desktop-style apps from an opinionated template, checks them by measurement (structure, code rules, screenshots, behavior) plus an optional Gemini design review, and exports a live static demo.

**Architecture:** One repo, `src/foundry/` package. The template lives inside the package (`src/foundry/template/`) and is copied by `foundry new` with `__TOKEN__` placeholder substitution (not Jinja, to avoid clashing with the template's own Jinja). Checks are independent modules returning `list[Finding]`; `check` orchestrates them and writes one report. Visual/behavior checks run the app in check mode under Playwright.

**Tech Stack:** Python 3.11+, Flask 3, Jinja2, sqlite3 (stdlib), Playwright (Python), pywebview (template only), `google-antigravity` SDK (optional extra `review`), pydantic 2, pytest.

**Spec:** `docs/superpowers/specs/2026-12-23-app-foundry-design.md`

## Global Constraints

- Python `>=3.11` (`tomllib` from stdlib). No Node/npm anywhere.
- Must work on **Windows first**, plus macOS and Linux: use `pathlib`; never shell out to bash-only tools; read text files with `newline=None` (CRLF-tolerant); report paths with forward slashes (`Path.as_posix()`).
- Generated apps: Flask + Jinja + plain CSS custom properties + plain ES-module JS; no build step.
- CSS class prefixes: components `c-`, layout `l-`, utilities `u-`. Components carry `data-component="<name>"`.
- Only `static/css/tokens.css` may contain raw colors, raw px spacing/font sizes, radii, shadows, z-index numbers.
- Naming: static/template files and folders `kebab-case`; Python modules `snake_case`; banned name words: `copy`, `new`, `final`, `old`, `backup`, `v<digits>`, `test<digits>`; no spaces.
- Package version `0.1.0`; `TEMPLATE_VERSION = 1`.
- Default viewports: `1024x700`, `1440x900`, `1920x1080`. Default scenarios: `empty`, `one`, `many`, `messy`. Default engine: `chromium`.
- Thresholds (defaults, configurable): alignment tolerance 6px, min hit target 24px, min contrast 4.5, filter required above 25 rows.
- Exit codes: `0` clean/warnings only, `1` errors found, `2` usage/setup problem.
- Public repo: `https://github.com/Jessfabian/app-foundry`. Template `requirements-dev.txt` pins `app-foundry @ git+https://github.com/Jessfabian/app-foundry@v0.1.0`.
- No tech-stack callouts in the example app UI.

## Review Focus

1. **Windows line endings and paths** — CRLF files and backslash paths must still trigger/clear rules identically; findings show forward-slash paths. (Tests in Tasks 6 and 7.)
2. **App fails to start or port busy** — `check` must report the app's last 40 stderr lines and exit 2 within 20s, never hang. (Test in Task 8.)
3. **Human app names** — `foundry new "My Cool App"` creates `my-cool-app/` with display name "My Cool App" everywhere visible. (Test in Task 4.)
4. **Run outside a project** — any `check`/`screen`/`update`/`export` without `foundry.toml` prints "Not a Foundry project (no foundry.toml found)" and exits 2. (Test in Task 1.)
5. **Playwright browsers missing** — `check` prints `python -m playwright install chromium`, exits 2; `check --fast` still works. (Test in Task 8.)

---

## File Structure

```
pyproject.toml                       # name app-foundry, script foundry=foundry.cli:main, extras: review
src/foundry/__init__.py              # __version__, TEMPLATE_VERSION
src/foundry/__main__.py              # python -m foundry
src/foundry/cli.py                   # argparse subcommands
src/foundry/config.py                # FoundryConfig, load_config, find_project_root
src/foundry/findings.py              # Finding, write_report
src/foundry/naming.py                # name helpers
src/foundry/themes.py                # THEMES, render_tokens
src/foundry/scaffold/new.py          # create_project
src/foundry/scaffold/screen.py       # add_screen
src/foundry/scaffold/update.py       # plan_update, apply_update
src/foundry/checks/structure.py
src/foundry/checks/code_rules.py
src/foundry/checks/server.py         # run_app context manager
src/foundry/checks/measure.js        # in-page measurement
src/foundry/checks/visual.py
src/foundry/checks/behavior.py
src/foundry/checks/runner.py         # run_check orchestration
src/foundry/review/reviewer.py
src/foundry/export.py
src/foundry/template/...             # the project template (Tasks 3a–3d)
tests/...                            # mirrors src
.github/workflows/ci.yml             # kit tests on ubuntu + windows
.github/workflows/pages.yml          # live demo
README.md
```

---

### Task 1: Package skeleton, config, findings, CLI shell

**Files:**
- Create: `pyproject.toml`, `src/foundry/__init__.py`, `src/foundry/__main__.py`, `src/foundry/cli.py`, `src/foundry/config.py`, `src/foundry/findings.py`, `.gitignore`
- Test: `tests/test_config.py`, `tests/test_findings.py`, `tests/test_cli.py`

**Interfaces:**
- Produces:
  - `find_project_root(start: Path) -> Path | None` (walks up to find `foundry.toml`)
  - `@dataclass FoundryConfig`: `root: Path, app_name: str, template_version: int, port: int=0, pages: list[str]=[], viewports: list[tuple[int,int]], scenarios: list[str], engines: list[str], alignment_tolerance_px: int=6, min_hit_target_px: int=24, min_contrast: float=4.5, filter_required_rows: int=25, states: list[StateConfig]=[], review_fail_on: str="never", review_max_total_tokens: int=200_000`
  - `@dataclass StateConfig`: `page: str, name: str, steps: list[dict[str,str]]`
  - `load_config(root: Path) -> FoundryConfig` (tables `[foundry]`, `[check]`, `[review]`, `[[states]]`; viewports parsed from `"WxH"`)
  - `@dataclass Finding`: `stage: str, severity: Literal["error","warning","idea"], rule: str, message: str, fix: str, file: str|None=None, page: str|None=None, selector: str|None=None, scenario: str|None=None, viewport: str|None=None, state: str|None=None, screenshot: str|None=None`
  - `write_report(findings: list[Finding], out_dir: Path, skipped: list[str]) -> tuple[Path, Path]` writes `report.md` (grouped by stage, errors first, counts header, "Skipped:" lines) and `report.json`
  - `cli.main(argv: list[str]|None=None) -> int`; `class ProjectError(Exception)` → message + exit 2

- [ ] **Step 1: Write failing tests**

```python
def test_load_config_defaults(tmp_path):
    (tmp_path/"foundry.toml").write_text('[foundry]\napp_name="Demo"\ntemplate_version=1\n')
    cfg = load_config(tmp_path)
    assert cfg.viewports == [(1024,700),(1440,900),(1920,1080)]
    assert cfg.scenarios == ["empty","one","many","messy"] and cfg.engines == ["chromium"]

def test_find_project_root_walks_up(tmp_path):
    (tmp_path/"foundry.toml").write_text('[foundry]\napp_name="D"\ntemplate_version=1\n')
    (tmp_path/"a"/"b").mkdir(parents=True)
    assert find_project_root(tmp_path/"a"/"b") == tmp_path

def test_report_orders_errors_first(tmp_path):
    md, js = write_report([Finding("code","warning","w","w msg","fix"), Finding("code","error","e","e msg","fix")], tmp_path, skipped=["review: no GEMINI_API_KEY"])
    text = md.read_text()
    assert text.index("e msg") < text.index("w msg") and "1 error" in text and "review: no GEMINI_API_KEY" in text
    assert json.loads(js.read_text())["counts"] == {"error":1,"warning":1,"idea":0}

def test_check_outside_project_exits_2(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["check","--fast"]) == 2
    assert "Not a Foundry project (no foundry.toml found)" in capsys.readouterr().err
```

- [ ] **Step 2: Run** `pytest tests -q` → FAIL (imports missing)
- [ ] **Step 3: Implement** the interfaces above. `cli` registers subcommands `new`, `screen`, `check` (`--fast`, `--review`, `--engine`), `update` (`--yes`), `export` (`--out`, `--base-path`, `--scenario`); unimplemented ones print "not implemented yet" and return 2. `pyproject.toml`: deps `flask>=3`, `playwright>=1.45`, `pydantic>=2`; extra `review = ["google-antigravity"]`; package data includes `template/**` and `checks/measure.js`.
- [ ] **Step 4: Run** `pytest tests -q` → PASS
- [ ] **Step 5: Commit** `feat: package skeleton, config, findings, cli`

---

### Task 2: Naming helpers and themes

**Files:**
- Create: `src/foundry/naming.py`, `src/foundry/themes.py`
- Test: `tests/test_naming.py`, `tests/test_themes.py`

**Interfaces:**
- Produces:
  - `slugify(display_name: str) -> str` ("My Cool App" → "my-cool-app")
  - `is_kebab_file(name: str) -> bool` (regex `^[a-z0-9]+(-[a-z0-9]+)*(\.[a-z0-9]+)+$`), `is_kebab_dir(name) -> bool`, `is_snake_module(name) -> bool`
  - `banned_word(name: str) -> str | None` (returns the offending word)
  - `@dataclass ScreenPaths: route: str, template: str, css: str, js: str, url: str, endpoint: str` and `screen_paths(screen: str) -> ScreenPaths` (`orders-list` → `app/routes/orders_list.py`, `app/templates/pages/orders-list.html`, `app/static/css/pages/orders-list.css`, `app/static/js/pages/orders-list.js`, `/orders-list`, `orders_list`)
  - `THEMES: dict[str, dict[str,str]]` with keys `calm`, `dark`, `warm` (semantic color tokens only)
  - `render_tokens(theme: str, accent: str) -> str` — full `tokens.css` text: `:root` with colors (theme + `--color-accent: <accent>` + derived `--color-accent-hover` via `color-mix`), spacing `--space-0..8` = `0,4,8,12,16,24,32,48,64px`, type scale `--font-size-xs..2xl` = `12,13,14,16,20,24,30px`, radii `--radius-sm/md/lg` = `4,6,10px`, shadows `--shadow-sm/md/lg`, z-index `--z-base/sticky/dropdown/modal/toast` = `0,10,100,1000,1100`, `--font-sans` system UI stack. Raises `ValueError` for unknown theme or accent not matching `^#[0-9a-fA-F]{6}$`.

- [ ] **Step 1: Write failing tests** — `slugify("My Cool App")=="my-cool-app"`; `slugify("  Ünïcode__Name!! ")=="unicode-name"`; `is_kebab_file("orders-list.css")` True, `"OrdersList.css"`/`"orders list.css"` False; `banned_word("readme-copy.md")=="copy"`, `banned_word("layout-v2.css")=="v2"`, `banned_word("discovery.css") is None`; `screen_paths("orders-list").route=="app/routes/orders_list.py"`; `"--space-4: 16px" in render_tokens("calm","#3b6cf6")`; `render_tokens("neon","#000000")` raises `ValueError`.
- [ ] **Step 2: Run** → FAIL
- [ ] **Step 3: Implement**
- [ ] **Step 4: Run** → PASS
- [ ] **Step 5: Commit** `feat: naming helpers and theme tokens`

---

### Task 3a: Template — app backend, data, scenarios

**Files (all under `src/foundry/template/`):**
- Create: `run.py`, `desktop.py`, `requirements.txt` (`flask>=3`, `pywebview>=5`), `requirements-dev.txt`, `foundry.toml`, `.gitignore` (`.venv/`, `__pycache__/`, `.foundry/`, `.env`, `*.db`, `.DS_Store`, `Thumbs.db`, `_site/`), `.gitattributes` (`* text=auto`), `app/__init__.py`, `app/db.py`, `app/seed.py`, `app/services/tasks.py`, `app/routes/tasks.py`, `app/routes/reports.py`, `app/routes/api.py`, `tests/test_tasks_service.py`
- Test: `tests/template/test_backend.py` (kit test that renders the template into tmp via a minimal copy helper and imports it)

**Interfaces:**
- Produces (inside generated apps):
  - `create_app(config: dict | None = None) -> Flask`; reads env `FOUNDRY_CHECK`, `FOUNDRY_SCENARIO`, `FOUNDRY_STATIC_EXPORT`; registers blueprints; `/` redirects to `/tasks`; context var `app_name`, `static_demo: bool`.
  - `db.get_db() -> sqlite3.Connection`; DB path: `%APPDATA%/<slug>/app.db` on Windows, `~/.local/share/<slug>/app.db` elsewhere; in check mode a temp file seeded via `seed.apply(conn, scenario)`.
  - `seed.SCENARIOS = ("empty","one","many","messy")`; `seed.apply(conn, name: str) -> None` (`many` = 1200 tasks; `messy` = 300-char titles, NULL due dates, emoji, `<script>` text).
  - Service `tasks`: `list_tasks(q: str="", status: str|None=None, sort: str="due") -> list[dict]`, `get_task(id: int) -> dict|None`, `create_task(title: str, status: str="todo", due: str|None=None) -> dict`, `update_task(id, **fields) -> dict`, `delete_task(id) -> None`, `summary() -> dict[str,int]`.
  - Routes: `GET /tasks` (page), `GET /reports` (page), JSON `GET/POST /api/tasks`, `PATCH/DELETE /api/tasks/<id>`.
  - `run.py`: `PORT` env (default 5000), host `127.0.0.1`. `desktop.py`: starts Flask in a thread on a free port, opens `webview.create_window(app_name, url, width=1280, height=800, min_size=(1024,700))`.
  - Placeholders used in template text: `__APP_NAME__`, `__APP_SLUG__`, `__TEMPLATE_VERSION__`, `__FOUNDRY_VERSION__`.

- [ ] **Step 1: Write failing test** — after rendering into tmp with `FOUNDRY_CHECK=1 FOUNDRY_SCENARIO=many`, test client `GET /tasks` is 200 and `/api/tasks` returns 1200 items; with `empty`, 0 items; `messy` page HTML contains `&lt;script&gt;` (escaped) and not `<script>alert`.
- [ ] **Step 2: Run** → FAIL
- [ ] **Step 3: Implement** the files above (services contain no Flask imports).
- [ ] **Step 4: Run** → PASS
- [ ] **Step 5: Commit** `feat(template): backend, sqlite, seed scenarios`

---

### Task 3b: Template — style system, components, core JS

**Files (under `src/foundry/template/app/`):**
- Create: `static/css/tokens.css` (placeholder `/* __TOKENS__ */`, filled by `render_tokens`), `static/css/base.css`, `static/css/layout.css`, `static/css/components.css`, `templates/base.html`, `templates/components/{button,icon-button,page-header,card,panel,split-pane,data-table,toolbar,field,modal,confirm,toast,tabs,badge,empty-state,loading,error-state}.html`, `static/js/core/{collapse,resize,filter,sort,modal,toast,persist,demo}.js`, `static/js/app.js`
- Test: `tests/template/test_components.py`

**Interfaces:**
- Produces:
  - Jinja macros, one per file, named after the file with `_` (e.g. `{% from "components/button.html" import button %}`); signatures: `button(label, variant="secondary", size="md", icon=None, action=None, type="button")`, `page_header(title, subtitle=None)` with `caller()` for actions slot rendered in `<div class="c-page-header__actions" data-region="page-actions">`, `panel(title, id, collapsible=True)`, `split_pane(id)` (two `caller` regions via `{% set %}` blocks — implementer's choice, documented in `design-system.md`), `data_table(id, columns, rows, row_actions=True, filterable=True, sortable=True, empty_title="Nothing here yet")`, `modal(id, title)`, `confirm(id, message, confirm_label="Delete")`, `field(name, label, type="text", help=None, error=None)`, `empty_state(title, body, action_label=None, action=None)`.
  - Every macro root has `data-component="<name>"` and `class="c-<name>"`; behavior attrs `data-collapsible`, `data-resizable`, `data-filterable`, `data-sortable`; actions use `data-action="<verb>"`.
  - `persist.js`: `save(key, value)`, `load(key, fallback)` via `localStorage` keyed `foundry:<slug>:<key>`.
  - `app.js` auto-wires all `[data-collapsible]`, `[data-resizable]`, `[data-filterable]`, `[data-sortable]`, `[data-modal-open]`, Escape closes modals; `demo.js` intercepts `fetch` writes when `body[data-static-demo]` and shows toast "Demo — changes aren't saved".
  - `base.html`: app shell (`l-shell`, header with app name, sidebar nav, `main`), links CSS in order tokens → base → layout → components → `{% block page_css %}`; demo banner when `static_demo`.
- Rules for these files: no raw colors/px outside tokens; buttons always inside header, toolbar, row, card footer, form, or modal.

- [ ] **Step 1: Write failing test** — render each macro in a throwaway Jinja env and assert root has matching `data-component` and `c-` class; assert no `style=` in any template file; assert `components.css` contains a rule for every `c-<name>` used by macros.
- [ ] **Step 2: Run** → FAIL
- [ ] **Step 3: Implement** — calm, tidy, professional desktop look: 14px base text, 8px rhythm, subtle borders, one accent, clear focus rings, sticky table header, row actions right-aligned and revealed on row hover/focus (always visible for keyboard focus).
- [ ] **Step 4: Run** → PASS
- [ ] **Step 5: Commit** `feat(template): style system, components, core behaviors`

---

### Task 3c: Template — example screens

**Files:** `src/foundry/template/app/templates/pages/{tasks,reports}.html`, `app/static/css/pages/{tasks,reports}.css`, `app/static/js/pages/{tasks,reports}.js`
- Test: `tests/template/test_screens.py`

**Interfaces:**
- Consumes: macros (3b), routes/services (3a).
- `tasks` page: page header "Tasks" with actions [New task (primary)]; collapsible "Filters" panel (status, search); resizable split pane: filterable/sortable data table left, detail panel right (edit, delete with confirm); new-task modal; empty state when no tasks.
- `reports` page: summary cards (counts by status) + small table of overdue tasks; empty state.
- Page CSS only arranges `l-`/page classes; no `c-` selectors.
- Add `[[states]]` to template `foundry.toml`: `tasks/new-task-modal` (`click [data-action=new-task]`), `tasks/select-first-row` (`click [data-component=data-table] tbody tr:first-child`), `tasks/delete-confirm` (select first row then `click [data-action=delete]`).

- [ ] **Step 1: Failing test** — rendered `/tasks` under `many` contains exactly one `[data-region=page-actions]` holding the New task button, a `[data-collapsible]` panel, a `[data-resizable]` split pane, a `[data-filterable]` table; under `empty`, contains `data-component="empty-state"`.
- [ ] **Step 2: Run** → FAIL
- [ ] **Step 3: Implement**
- [ ] **Step 4: Run** → PASS
- [ ] **Step 5: Commit** `feat(template): example tasks and reports screens`

---

### Task 3d: Template — AI rules, docs, hooks, CI

**Files (under `src/foundry/template/`):** `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursor/rules/foundry.mdc` (frontmatter `alwaysApply: true`), `.github/copilot-instructions.md`, `.claude/settings.json` (Stop hook running `python -m foundry check`), `docs/app-map.md`, `docs/design-system.md`, `docs/ux-checklist.md`, `.github/workflows/foundry-check.yml`, `README.md`
- Test: `tests/template/test_docs.py`

**Content decisions:**
- `AGENTS.md` sections exactly: "Read first", "Think about the whole app", "Where things go", "Style rules", "Adding a screen", "Done means checked". Under 150 lines. Must state the `c-/l-/u-` prefixes, the naming rules, "no `style=`, no `<style>`, no raw colors or px outside tokens.css", `python -m foundry screen <name>`, "add seed data for new screens to every scenario in app/seed.py", "add a `[[states]]` entry for every modal, detail pane and error path", and "Run `python -m foundry check`; fix every error; never say it looks fine without running it."
- Pointer files: one or two lines, each containing `AGENTS.md`.
- `ux-checklist.md`: spec §5.6 categories as checkbox lists.
- `app-map.md`: per-screen template block (Purpose, Data, Actions & where they sit, States, Checklist answers) filled for `tasks` and `reports`.
- Antigravity hook: check `https://antigravity.google/docs/hooks.md` for the current format; add only if it's a project-level file; otherwise note in README.
- `foundry-check.yml`: on push/PR, `ubuntu-latest`, Python 3.12, install both requirement files, `python -m playwright install --with-deps chromium`, `python -m foundry check`, upload `.foundry/` as artifact.

- [ ] **Step 1: Failing test** — every pointer file contains `AGENTS.md`; `AGENTS.md` has the six headings and is < 150 lines; `.claude/settings.json` parses and contains `foundry check`.
- [ ] **Step 2–4:** run → FAIL, implement, run → PASS
- [ ] **Step 5: Commit** `feat(template): AI rules, docs, CI workflow`

---

### Task 4: `foundry new`

**Files:** Create `src/foundry/scaffold/new.py`; modify `cli.py`
- Test: `tests/test_new.py`

**Interfaces:**
- Consumes: `slugify`, `render_tokens`, template dir via `importlib.resources.files("foundry")/"template"`.
- Produces: `create_project(parent: Path, display_name: str, theme: str="calm", accent: str="#3b6cf6", blank: bool=False, git: bool=True) -> Path`; CLI `foundry new NAME [--theme calm|dark|warm] [--accent #RRGGBB] [--blank] [--no-git]`.
- Behavior: refuse if target exists and is non-empty (exit 2, message names the folder); copy template; replace placeholders in text files (`.py .html .css .js .md .toml .txt .json .yml .mdc`); write tokens; `--blank` removes example screens/state entries/seed rows and leaves an empty `home` screen; `git init` and initial commit if git is available (skip with a note if not). Hook installation is added to this flow in Task 9.

- [ ] **Step 1: Failing tests** — `create_project(tmp, "My Cool App")` → `tmp/"my-cool-app"` exists, `foundry.toml` has `app_name = "My Cool App"` and `template_version = 1`, no file contains `__APP_`; `tokens.css` contains `--color-accent: #3b6cf6`; second call raises `ProjectError`; `--blank` has no `pages/tasks.html`.
- [ ] **Step 2–4:** FAIL → implement → PASS
- [ ] **Step 5: Commit** `feat: foundry new`

---

### Task 5: `foundry screen`

**Files:** Create `src/foundry/scaffold/screen.py`; modify `cli.py`
- Test: `tests/test_screen.py`

**Interfaces:**
- Consumes: `screen_paths`, `find_project_root`.
- Produces: `add_screen(root: Path, screen: str, with_css: bool=False, with_js: bool=False) -> list[Path]`; CLI `foundry screen NAME [--css] [--js]`.
- Writes route blueprint (registered by appending an import + `register_blueprint` line inside the marked block `# foundry:blueprints` in `app/__init__.py`), page template extending `base.html` with `page_header`, optional page css/js, sidebar nav entry inside `{# foundry:nav #}` block in `base.html`, a `## <screen>` section in `docs/app-map.md`, and a `# foundry:seed:<screen>` stub inside each scenario in `app/seed.py`. Rejects non-kebab or banned names (exit 2) and existing screens.

- [ ] **Step 1: Failing tests** — after `add_screen(project, "orders-list", with_css=True)` the four paths exist, `create_app()` serves `/orders-list` with 200, `app-map.md` contains `## orders-list`; `add_screen(project, "Orders")` raises `ProjectError`.
- [ ] **Step 2–4:** FAIL → implement → PASS
- [ ] **Step 5: Commit** `feat: foundry screen`

---

### Task 6: Structure & naming check

**Files:** Create `src/foundry/checks/structure.py`
- Test: `tests/checks/test_structure.py`

**Interfaces:**
- Produces: `check_structure(cfg: FoundryConfig) -> list[Finding]` (stage `"structure"`). Rules (`rule` ids): `junk-file` (error), `bad-name` (error; kebab for `app/static/**`, `app/templates/**`, `docs/**`; snake for `**/*.py`), `banned-word` (error), `space-in-name` (error), `unexpected-top-level` (warning; allowed: template top-level set + `.git`, `.venv`, `venv`, `.foundry`, `_site`, `node_modules` ignored entirely), `duplicate-folder` (error; two dirs with identical file listings under different names), `pointer-missing` (error; pointer file absent or lacks `AGENTS.md`).
- Skip: `.git`, `.venv`, `venv`, `__pycache__`, `.foundry`, `_site`, `node_modules`.

- [ ] **Step 1: Failing tests** — fresh project → `[]`; adding `app/static/css/Layout Copy.css` → `bad-name`, `banned-word`, `space-in-name`; adding `.DS_Store` → `junk-file`; deleting `GEMINI.md` → `pointer-missing`; findings' `file` uses `/`.
- [ ] **Step 2–4:** FAIL → implement → PASS
- [ ] **Step 5: Commit** `feat(check): structure and naming`

---

### Task 7: Code rules check

**Files:** Create `src/foundry/checks/code_rules.py`
- Test: `tests/checks/test_code_rules.py`

**Interfaces:**
- Produces: `check_code_rules(cfg: FoundryConfig) -> list[Finding]` (stage `"code"`), each with `file` and line in `message` (`"line 12: ..."`). Rules:
  - `inline-style` (error): `\sstyle\s*=` in `app/templates/**/*.html`
  - `style-block` (error): `<style` in templates
  - `raw-color` (error): `#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(` in CSS outside `tokens.css` (ignore inside comments)
  - `raw-spacing` (error): in CSS outside tokens, declarations for `margin*|padding*|gap|row-gap|column-gap|inset|top|right|bottom|left|font-size` with `\d+(\.\d+)?(px|rem|em)` other than `0`
  - `important` (warning): `!important`
  - `component-outside-components` (error): selector containing `.c-` defined in any CSS other than `components.css`
  - `js-inline-style` (warning): `\.style\.(?!width|height|setProperty)` in `app/static/js/**`
  - `unused-css` (warning): CSS file under `static/css` not linked in `base.html` and not `pages/<screen>.css` for an existing page template
- Rules carry `min_template_version: int = 1`; skip when `cfg.template_version` is lower.

- [ ] **Step 1: Failing tests** — fresh project → `[]`; one test per rule with a minimal offending snippet; the same snippet saved with CRLF endings yields the same findings and line numbers.
- [ ] **Step 2–4:** FAIL → implement → PASS
- [ ] **Step 5: Commit** `feat(check): code rules`

---

### Task 8: App runner and visual measurement

**Files:** Create `src/foundry/checks/server.py`, `src/foundry/checks/measure.js`, `src/foundry/checks/visual.py`
- Test: `tests/checks/test_server.py`, `tests/checks/test_visual.py` (marked `@pytest.mark.browser`)

**Interfaces:**
- Produces:
  - `class SetupError(Exception)` (→ exit 2)
  - `run_app(root: Path, scenario: str, port: int = 0, timeout: float = 20.0) -> ContextManager[str]` — subprocess `sys.executable run.py` with `PORT`, `FOUNDRY_CHECK=1`, `FOUNDRY_SCENARIO`; waits for HTTP 200 on `/`; on exit or timeout raises `SetupError` including the last 40 stderr lines; always terminates the process (Windows-safe: `proc.terminate()` then `kill()` after 5s).
  - `discover_pages(base_url: str, root: Path) -> list[str]` — uses `cfg.pages` if set, else imports the app's `create_app()` in a subprocess and lists parameter-less GET rules excluding `/api/*`, `/static/*` and redirects.
  - `@dataclass Shot: page: str, scenario: str, viewport: str, state: str|None, engine: str, path: Path`
  - `check_visual(cfg: FoundryConfig, out_dir: Path, engine: str) -> tuple[list[Finding], list[Shot]]` — for each scenario → pages (+ states, Task 9) → viewports: navigate, wait for `networkidle`, run `measure.js` with options `{alignTol, minHit, minContrast}`, full-page screenshot to `out_dir/screenshots/<scenario>/<page-slug>[--<state>]--<WxH>.png`, collect console errors (`console-error`, error) and failed requests (`request-failed`, error).
  - Missing browser: catch Playwright's executable-missing error → `SetupError("Playwright browser not installed. Run: python -m playwright install chromium")`.
- `measure.js` returns `[{rule, severity, selector, message, fix, box:{x,y,w,h}}]`. Rules (algorithm decided here):
  - `overlap` (error): visible interactive elements (`a,button,input,select,textarea,[role=button],[tabindex]`) whose rects intersect > 4px² where neither contains the other.
  - `page-scroll-x` (error): `document.documentElement.scrollWidth > innerWidth + 1`.
  - `clipped-text` (warning): element with text whose `scrollWidth > clientWidth + 1` and computed `overflow` hidden/clip and no `text-overflow: ellipsis`.
  - `off-scale-spacing` (warning): computed margin/padding/gap px values not in the set of `--space-*` values read from `:root` (ignore `auto`, 0, and values from `[data-resizable]` sizing).
  - `misaligned` (warning): children of the same flex/grid container whose left (row) or top (column) edges differ by 1..`alignTol` px.
  - `floating-action` (error): visible `button`/`[data-action]` without ancestor in `header, .c-toolbar, tr, .c-card__footer, form, .c-modal, .c-page-header__actions, nav, .c-panel__header, .c-empty-state, .c-split-pane__toolbar`.
  - `page-actions-placement` (error): `[data-region=page-actions]` right edge more than 24px from its page header's content right edge.
  - `small-target` (warning): interactive element smaller than `minHit` in either dimension.
  - `low-contrast` (warning): text color vs resolved background ratio below `minContrast` (WCAG formula; walk up for first non-transparent background).
  - Selectors: shortest unique of `#id`, `[data-component]`+`nth-of-type` path.

- [ ] **Step 1: Failing tests** — `run_app` on a project whose `run.py` raises `RuntimeError("boom")` raises `SetupError` containing `boom` within 20s; fixture HTML pages (served from tmp) each triggering exactly one rule produce that rule; the fresh template project under all scenarios/viewports produces zero errors.
- [ ] **Step 2–4:** FAIL → implement → PASS (`pytest -m browser` after `python -m playwright install chromium`)
- [ ] **Step 5: Commit** `feat(check): app runner and visual measurement`

---

### Task 9: Behavior checks, states, check orchestration, pre-commit hook

**Files:** Create `src/foundry/checks/behavior.py`, `src/foundry/checks/runner.py`, `src/foundry/template/.foundry-hooks/pre-commit`; modify `visual.py` (states), `cli.py`, `scaffold/new.py` (hook install)
- Test: `tests/checks/test_behavior.py` (browser), `tests/checks/test_runner.py`

**Interfaces:**
- Consumes: Tasks 6–8.
- Produces:
  - `apply_state(page, state: StateConfig) -> None` — steps are one-key dicts: `click`, `fill` (`{"fill": "sel", "value": "x"}`), `press` (`{"press": "Escape"}`), `select`, `wait` (selector). Failing step → finding `state-step-failed` (error).
  - Auto-states without config: each `[data-modal-open]` trigger opens its modal (state name `modal:<id>`).
  - `check_behavior(page, url: str, cfg, scenario: str, viewport: str) -> list[Finding]` (stage `"behavior"`): `collapse-broken` (collapsible content stays visible after toggle, or doesn't return), `resize-broken` (drag handle 80px doesn't change width ≥ 40px, or size lost after reload), `filter-broken` (typing first row's first-cell text into the filter doesn't reduce visible rows under `many`), `modal-escape` (Escape doesn't close an open modal), `filter-missing` (warning: table with > `filter_required_rows` rows and no `data-filterable`). Runs once per page at the middle viewport.
  - `run_check(root: Path, fast: bool=False, review: bool=False, engines: list[str]|None=None) -> int` — runs structure, code, then (unless fast) visual + behavior for each engine, then review; writes report to `root/.foundry/`; prints a summary (`N errors, M warnings — see .foundry/report.md`); returns exit code per Global Constraints; `SetupError` → message, return 2.
  - Hook file `.foundry-hooks/pre-commit`: `#!/bin/sh` + `exec python -m foundry check --fast` (Git for Windows runs hooks with its bundled sh). `install_hook(root: Path) -> None` copies it to `.git/hooks/pre-commit` (mode 755).

- [ ] **Step 1: Failing tests** — fixture page with a collapsible panel lacking JS → `collapse-broken`; template project → no behavior errors; `run_check(project, fast=True)` with an inline style added returns 1 and `report.md` lists `inline-style`; clean project fast → 0; `git commit` in a fresh project with an inline style is blocked (skip test if git missing).
- [ ] **Step 2–4:** FAIL → implement → PASS
- [ ] **Step 5: Commit** `feat(check): behavior, states, runner, pre-commit hook`

---

### Task 10: Annotated screenshots

**Files:** Modify `src/foundry/checks/visual.py`
- Test: extend `tests/checks/test_visual.py`

**Interfaces:**
- Before screenshot, inject an overlay (absolutely positioned outlines with rule labels, `z-index: 2147483647`) for findings with `box`, take `--annotated.png` alongside the clean one, then remove overlay. `Finding.screenshot` points to the annotated file (relative posix path from `.foundry/`).

- [ ] **Step 1: Failing test** — fixture with one overlap → annotated PNG exists and differs from the clean PNG; finding's `screenshot` ends with `--annotated.png`.
- [ ] **Step 2–4:** FAIL → implement → PASS
- [ ] **Step 5: Commit** `feat(check): annotated screenshots`

---

### Task 11: AI design reviewer

**Files:** Create `src/foundry/review/reviewer.py`; modify `runner.py`
- Test: `tests/review/test_reviewer.py`

**Interfaces:**
- Consumes: `Shot` list, `FoundryConfig`, prior findings.
- Produces:
  - pydantic `ReviewItem(page: str, severity: Literal["error","warning","idea"], area: str, issue: str, why: str, fix: str)`, `ReviewResult(items: list[ReviewItem])`
  - `review(cfg, shots: list[Shot], findings: list[Finding], run_agent: Callable[[str, list[Path]], ReviewResult] | None = None) -> tuple[list[Finding], str|None]` — returns (findings with stage `"review"`, skip reason). No `GEMINI_API_KEY` in env or `.env` → `([], "review: no GEMINI_API_KEY set")`. Sends one screenshot per page/state at the middle viewport under `many` plus `empty` (max 12 images). Severity mapped to `warning` unless `cfg.review_fail_on == "error"`.
  - Default `run_agent` uses the `google-antigravity` SDK: follow the skill's `examples/getting_started/structured_output.md`, `multimodal.md`, and `budget_limits.md` (token budget = `cfg.review_max_total_tokens`). Model ID: read `references/agent_configuration.md`; don't guess. Prompt: demanding senior product designer reviewing a desktop app; includes `app-map.md`, `design-system.md`, `ux-checklist.md`, and a bullet list of already-measured findings to avoid repeating. SDK not installed → skip reason `review: install with pip install "app-foundry[review]"`.

- [ ] **Step 1: Failing tests** — no key → skip reason; fake `run_agent` returning two items → two `review` findings with page and fix; `review_fail_on="error"` keeps an `error` item as error; images capped at 12.
- [ ] **Step 2–4:** FAIL → implement → PASS
- [ ] **Step 5: Commit** `feat: AI design reviewer`

---

### Task 12: `foundry update`

**Files:** Create `src/foundry/scaffold/update.py`; modify `cli.py`
- Test: `tests/test_update.py`

**Interfaces:**
- Produces: `KIT_OWNED: tuple[str,...] = ("AGENTS.md","CLAUDE.md","GEMINI.md",".cursor/rules/foundry.mdc",".github/copilot-instructions.md",".claude/settings.json","docs/ux-checklist.md",".foundry-hooks/pre-commit",".github/workflows/foundry-check.yml")`; `@dataclass FileChange(path: str, kind: Literal["add","modify"], diff: str)`; `plan_update(root) -> tuple[list[FileChange], list[str]]` (second list = template components/macros not present in project, as "new components available"); `apply_update(root, changes) -> None` (writes files, bumps `template_version` in `foundry.toml`, reinstalls hook). CLI prints diffs and asks `Apply? [y/N]`; `--yes` skips prompt. Never writes outside `KIT_OWNED`.

- [ ] **Step 1: Failing tests** — edit project `AGENTS.md` → plan shows a modify; `apply_update` restores it; an edited `tokens.css` is never in the plan; deleting `components/tabs.html` lists `tabs` as available.
- [ ] **Step 2–4:** FAIL → implement → PASS
- [ ] **Step 5: Commit** `feat: foundry update`

---

### Task 13: Static export, live demo, kit CI, README

**Files:** Create `src/foundry/export.py`, `.github/workflows/ci.yml`, `.github/workflows/pages.yml`, `README.md`; modify `cli.py`
- Test: `tests/test_export.py`

**Interfaces:**
- Produces: `export_static(root: Path, out: Path, base_path: str="/", scenario: str="many") -> list[Path]` — imports the app with `FOUNDRY_CHECK=1`, `FOUNDRY_SCENARIO`, `FOUNDRY_STATIC_EXPORT=1`; uses the test client with `environ_base={"SCRIPT_NAME": base_path.rstrip("/")}` so `url_for` emits prefixed URLs; writes each discovered page to `out/<page>/index.html` and `/` to `out/index.html`; copies `app/static` to `out/static`; writes `.nojekyll`. Pages embed their data as JSON in `<script type="application/json" id="page-data">` so detail views work without the API.
- `ci.yml`: matrix `ubuntu-latest`, `windows-latest`; Python 3.11 and 3.12; `pip install -e .[review] pytest`; `python -m playwright install --with-deps chromium` (no `--with-deps` on Windows); `pytest`.
- `pages.yml`: on push to `main` + manual; `pip install .`; `foundry new "Task Desk" --no-git` into `_build`; `foundry export --out _site --base-path /app-foundry/` from `_build/task-desk`; `actions/upload-pages-artifact` + `actions/deploy-pages`.
- `README.md`: what it is, install (`pip install git+https://github.com/Jessfabian/app-foundry`), `python -m playwright install chromium`, quick start on Windows PowerShell (`py -m venv .venv`, `.venv\Scripts\Activate.ps1`, `foundry new "My App"`, `python desktop.py`, `foundry check`), optional review setup (Google AI Studio key link `https://aistudio.google.com/app/api-keys`, `pip install "app-foundry[review]"`), commands table, link to live demo.

- [ ] **Step 1: Failing tests** — export of a fresh project with base path `/app-foundry/` produces `index.html`, `tasks/index.html`, `static/css/tokens.css`, `.nojekyll`; every `href`/`src` starting with `/` in exported HTML starts with `/app-foundry/`; `body` has `data-static-demo`; `run_check` on the exported site's source project still passes.
- [ ] **Step 2–4:** FAIL → implement → PASS
- [ ] **Step 5: Commit** `feat: static export, live demo, CI, README`

---

### Task 14: End-to-end verification

**Files:** Create `tests/test_e2e.py` (browser)

- [ ] **Step 1: Write test** — `foundry new "E2E App"` → `foundry check` exits 0 with 0 errors; `foundry screen inventory --css` → check still 0; introduce a messy change set (inline style, `.c-button` rule in page CSS, a `Copy` file, a floating button in the middle of `inventory.html`) → exit 1 with `inline-style`, `component-outside-components`, `banned-word`, `floating-action` all in `report.json`; `foundry export` succeeds.
- [ ] **Step 2: Run** `pytest -m browser tests/test_e2e.py -v` → PASS
- [ ] **Step 3: Run full suite** `pytest -q` → all pass
- [ ] **Step 4: Commit** `test: end-to-end flow`

After this task: create the public GitHub repo `Jessfabian/app-foundry`, push `main`, tag `v0.1.0`, enable Pages (source: GitHub Actions), and confirm the demo is live at `https://jessfabian.github.io/app-foundry/`.
