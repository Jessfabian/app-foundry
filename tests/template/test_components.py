"""Template style system: component macros, CSS files and the app shell."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import textwrap
from html.parser import HTMLParser
from pathlib import Path

import pytest
from jinja2 import Environment, FileSystemLoader, StrictUndefined

from foundry.scaffold.render import TEMPLATE_DIR

APP = TEMPLATE_DIR / "app"
TEMPLATES = APP / "templates"
COMPONENTS = TEMPLATES / "components"
CSS = APP / "static" / "css"
JS = APP / "static" / "js"

# One snippet per component file; each renders the macro so its root element can be inspected.
SNIPPETS: dict[str, str] = {
    "button": '{{ button("Save", variant="primary", icon="plus", action="save") }}',
    "icon-button": '{{ icon_button("trash", "Delete task", action="delete") }}',
    "icon": '{{ icon("edit") }}',
    "page-header": '{% call page_header("Tasks", subtitle="All work") %}<button>New</button>{% endcall %}',
    "card": '{% set footer %}<button>Open</button>{% endset %}{% call card("Open", footer=footer) %}12{% endcall %}',
    "panel": '{% call panel("Filters", "filters") %}<p>body</p>{% endcall %}',
    "split-pane": (
        "{% set list_pane %}<p>list</p>{% endset %}{% set detail_pane %}<p>detail</p>{% endset %}"
        '{{ split_pane("tasks-split", start=list_pane, end=detail_pane) }}'
    ),
    "data-table": (
        '{{ data_table("tasks-table", [{"key": "title", "label": "Title"}, {"key": "due", "label": "Due"}],'
        ' [{"id": 1, "title": "Write", "due": "2026-01-01"}, {"id": 2, "title": "Ship", "due": None}]) }}'
    ),
    "toolbar": '{% call toolbar("Bulk actions") %}<button>Go</button>{% endcall %}',
    "field": '{{ field("title", "Title", help="Short and clear", error="Required") }}',
    "modal": '{% call modal("new-task", "New task") %}<p>form</p>{% endcall %}',
    "confirm": '{{ confirm("delete-task", "Delete this task?") }}',
    "toast": "{{ toast() }}",
    "tabs": '{{ tabs("views", [{"key": "a", "label": "All", "href": "#a"}, {"key": "b", "label": "Mine", "href": "#b"}], active="a") }}',
    "badge": '{{ badge("Done", tone="success") }}',
    "empty-state": '{{ empty_state("No tasks yet", "Create one to get started.", action_label="New task", action="new-task") }}',
    "loading": "{{ loading() }}",
    "error-state": '{{ error_state("Could not load tasks", "Check the connection.", action_label="Try again", action="retry") }}',
}

# Extra renders so every variant/size/state class is exercised for the CSS coverage test.
VARIANT_SNIPPETS = [
    *(f'{{{{ button("B", variant="{v}", size="{s}") }}}}' for v in ("primary", "secondary", "ghost", "danger") for s in ("sm", "md", "lg")),
    *(f'{{{{ icon_button("plus", "Add", variant="{v}", size="{s}") }}}}' for v in ("ghost", "secondary", "danger") for s in ("sm", "md")),
    *(f'{{{{ badge("B", tone="{t}") }}}}' for t in ("neutral", "accent", "success", "warning", "danger")),
    '{{ field("notes", "Notes", type="textarea") }}',
    '{{ field("status", "Status", type="select", options=[("todo", "To do"), ("done", "Done")], value="done") }}',
    '{{ data_table("empty-table", [{"key": "title", "label": "Title"}], []) }}',
    '{% set edit %}<button>Edit</button>{% endset %}{% call panel("Details", "details", collapsible=False, actions=edit) %}x{% endcall %}',
]


def macro_name(component: str) -> str:
    return component.replace("-", "_")


def env() -> Environment:
    return Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True, undefined=StrictUndefined)


def render(component: str, snippet: str) -> str:
    source = f'{{% from "components/{component}.html" import {macro_name(component)} %}}' + snippet
    return env().from_string(source).render()


class FirstTag(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tag: str | None = None
        self.attrs: dict[str, str | None] = {}

    def handle_starttag(self, tag, attrs):
        if self.tag is None:
            self.tag, self.attrs = tag, dict(attrs)


class AllClasses(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.classes: set[str] = set()

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key == "class" and value:
                self.classes.update(value.split())


def root_of(html: str) -> FirstTag:
    parser = FirstTag()
    parser.feed(html)
    return parser


def test_every_component_file_has_a_snippet():
    files = {p.stem for p in COMPONENTS.glob("*.html")}
    assert files == set(SNIPPETS)


@pytest.mark.parametrize("component", sorted(SNIPPETS))
def test_macro_root_carries_component_name_and_class(component):
    html = render(component, SNIPPETS[component])
    root = root_of(html)
    assert root.tag is not None, f"{component} rendered nothing"
    assert root.attrs.get("data-component") == component
    assert f"c-{component}" in (root.attrs.get("class") or "").split()


def test_page_header_actions_slot():
    html = render("page-header", SNIPPETS["page-header"])
    assert 'class="c-page-header__actions" data-region="page-actions"' in html
    assert "<button>New</button>" in html
    plain = render("page-header", '{{ page_header("Reports") }}')
    assert "page-actions" not in plain


def test_behavior_attributes():
    assert "data-collapsible" in render("panel", SNIPPETS["panel"])
    assert "data-collapsible" not in render("panel", '{% call panel("D", "d", collapsible=False) %}x{% endcall %}')
    assert "data-resizable" in render("split-pane", SNIPPETS["split-pane"])
    table = render("data-table", SNIPPETS["data-table"])
    assert "data-filterable" in table and "data-sortable" in table
    assert 'data-action="delete"' in table and 'data-action="sort"' in table
    bare = render("data-table", '{{ data_table("t", ["title"], [{"id": 1, "title": "x"}], row_actions=False, filterable=False, sortable=False) }}')
    assert "data-filterable" not in bare and "data-sortable" not in bare and "data-action" not in bare


def test_button_signature_and_extra_attributes():
    html = render("button", '{{ button("Add", "primary", "sm", type="submit", data_modal_open="new-task", disabled=True) }}')
    root = root_of(html)
    assert root.attrs["type"] == "submit"
    assert root.attrs["data-modal-open"] == "new-task"
    assert "disabled" in root.attrs
    assert "c-button--primary" in root.attrs["class"] and "c-button--sm" in root.attrs["class"]


def test_data_table_empty_and_missing_values():
    empty = render("data-table", '{{ data_table("t", ["title"], [], empty_title="No tasks yet") }}')
    assert 'data-component="empty-state"' in empty and "No tasks yet" in empty
    table = render("data-table", SNIPPETS["data-table"])
    assert table.count('class="c-data-table__row"') == 2
    assert "—" in table  # missing due date shown as a dash, never "None"
    assert "None" not in table


def test_split_pane_regions():
    html = render("split-pane", SNIPPETS["split-pane"])
    assert "<p>list</p>" in html and "<p>detail</p>" in html
    assert 'role="separator"' in html and "data-resize-handle" in html


def test_confirm_defaults_to_delete_label():
    html = render("confirm", SNIPPETS["confirm"])
    assert "Delete this task?" in html and ">Delete<" in html and 'value="confirm"' in html


def test_no_inline_styles_in_templates():
    for path in TEMPLATES.rglob("*.html"):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"\sstyle\s*=", text), path
        assert "<style" not in text, path


def test_components_css_covers_every_class_used_by_macros():
    css = (CSS / "components.css").read_text(encoding="utf-8")
    parser = AllClasses()
    for component, snippet in SNIPPETS.items():
        parser.feed(render(component, snippet))
    for snippet in VARIANT_SNIPPETS:
        component = re.search(r"(\w+)\(", snippet).group(1).replace("_", "-")
        parser.feed(render(component, snippet))
    used = {c for c in parser.classes if c.startswith("c-")}
    assert {f"c-{name}" for name in SNIPPETS} <= used
    missing = sorted(c for c in used if not re.search(rf"\.{re.escape(c)}(?![\w-])", css))
    assert missing == [], missing


def _strip_comments(css: str) -> str:
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def test_tokens_css_is_only_the_placeholder():
    assert (CSS / "tokens.css").read_text(encoding="utf-8").strip() == "/* __TOKENS__ */"


@pytest.mark.parametrize("name", ["base.css", "layout.css", "components.css"])
def test_no_raw_values_outside_tokens(name):
    css = _strip_comments((CSS / name).read_text(encoding="utf-8"))
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(", css)
    spacing = re.compile(
        r"(?:^|[;{\s])(margin[\w-]*|padding[\w-]*|gap|row-gap|column-gap|inset[\w-]*|top|right|bottom|left|font-size)"
        r"\s*:[^;}]*\b\d+(\.\d+)?(px|rem|em)\b"
    )
    assert not spacing.search(css)
    assert "!important" not in css
    if name != "components.css":
        assert not re.search(r"\.c-[\w-]", css), f"component selectors belong in components.css, not {name}"
    assert not re.search(r"z-index\s*:\s*-?\d", css)


def test_only_emitted_tokens_are_used(rendered_project):
    project = rendered_project()
    tokens = (project / "app" / "static" / "css" / "tokens.css").read_text(encoding="utf-8")
    defined = set(re.findall(r"(--[\w-]+)\s*:", tokens))
    for name in ("base.css", "layout.css", "components.css"):
        css = (CSS / name).read_text(encoding="utf-8")
        local = set(re.findall(r"(--[\w-]+)\s*:", css))
        used = set(re.findall(r"var\((--[\w-]+)\s*\)", css))  # vars with a fallback may be set by JS
        assert used - defined - local == set(), name
    assert "var(--font-size-base)" in (CSS / "base.css").read_text(encoding="utf-8")


def test_js_core_files_exist_and_avoid_inline_style():
    for name in ("collapse", "resize", "filter", "sort", "modal", "toast", "persist", "demo"):
        assert (JS / "core" / f"{name}.js").is_file(), name
    for path in JS.rglob("*.js"):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"\.style\.(?!width|height|setProperty)", text), path
    persist = (JS / "core" / "persist.js").read_text(encoding="utf-8")
    assert "export function save(key, value)" in persist and "export function load(key, fallback)" in persist
    assert "foundry:" in persist


def test_base_html_shell_and_markers():
    base = (TEMPLATES / "base.html").read_text(encoding="utf-8")
    order = [base.index(f"css/{name}.css") for name in ("tokens", "base", "layout", "components")]
    assert order == sorted(order)
    assert order[-1] < base.index("{% block page_css %}")
    start, end = base.index("{# foundry:nav #}"), base.index("{# foundry:nav:end #}")
    nav = base[start:end]
    assert "tasks.page" in nav and "reports.page" in nav
    assert "l-shell" in base and "<main" in base and "js/app.js" in base


SHELL_PROBE = textwrap.dedent(
    """
    import json
    from app import create_app

    app = create_app()
    page = app.test_client().get("/tasks")
    print(json.dumps({"status": page.status_code, "html": page.get_data(as_text=True)}))
    """
)


def _shell(project: Path, **extra_env: str) -> dict:
    env_vars = {k: v for k, v in os.environ.items() if not k.startswith("FOUNDRY_")}
    env_vars.update({"FOUNDRY_CHECK": "1", "FOUNDRY_SCENARIO": "one", **extra_env})
    proc = subprocess.run(
        [sys.executable, "-c", SHELL_PROBE], cwd=project, env=env_vars, capture_output=True, text=True, timeout=60
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout.strip().splitlines()[-1])


def test_rendered_shell_exposes_slug_and_no_demo_by_default(rendered_project):
    result = _shell(rendered_project())
    assert result["status"] == 200
    html = result["html"]
    assert 'data-app-slug="demo-app"' in html
    assert "data-static-demo" not in html
    assert "Demo App" in html
    assert 'aria-current="page"' in html
    assert 'data-component="toast"' in html


def test_rendered_shell_marks_static_demo(rendered_project):
    html = _shell(rendered_project(), FOUNDRY_STATIC_EXPORT="1")["html"]
    assert "data-static-demo" in html
    assert "changes aren't saved" in html.replace("&#39;", "'")
