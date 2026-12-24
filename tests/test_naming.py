import pytest

from foundry.naming import (
    ScreenPaths,
    banned_word,
    is_kebab_dir,
    is_kebab_file,
    is_snake_module,
    screen_paths,
    slugify,
)


def test_slugify_human_name():
    assert slugify("My Cool App") == "my-cool-app"


def test_slugify_transliterates_and_collapses():
    assert slugify("  Ünïcode__Name!! ") == "unicode-name"
    assert slugify("Café -- Orders 2") == "cafe-orders-2"


def test_slugify_transliterates_special_letters():
    assert slugify("Straße") == "strasse"
    assert slugify("Æsir Øl Łódź Œuvre Đak Þór") == "aesir-ol-lodz-oeuvre-dak-thor"


def test_slugify_rejects_empty_result():
    with pytest.raises(ValueError):
        slugify("!!! ")


@pytest.mark.parametrize("name", ["orders-list.css", "base.html", "app.min.js", "a1-b2.css"])
def test_is_kebab_file_true(name):
    assert is_kebab_file(name)


@pytest.mark.parametrize("name", ["OrdersList.css", "orders list.css", "orders_list.css", "orders", "-a.css", "a.css\n"])
def test_is_kebab_file_false(name):
    assert not is_kebab_file(name)


def test_is_kebab_dir():
    assert is_kebab_dir("pages") and is_kebab_dir("orders-list")
    assert not is_kebab_dir("Pages") and not is_kebab_dir("orders_list") and not is_kebab_dir("a.b")
    assert not is_kebab_dir("orders\n")


def test_is_snake_module():
    for ok in ["orders_list.py", "seed.py", "__init__.py", "_helpers.py", "orders_list"]:
        assert is_snake_module(ok), ok
    for bad in ["orders-list.py", "OrdersList.py", "orders list.py", "orders__list.py", "seed.py\n", "seed\n"]:
        assert not is_snake_module(bad), bad


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("readme-copy.md", "copy"),
        ("layout-v2.css", "v2"),
        ("test2.js", "test2"),
        ("new_orders.py", "new"),
        ("Final Report.html", "final"),
        ("orders.old.css", "old"),
        ("backup", "backup"),
    ],
)
def test_banned_word_found(name, word):
    assert banned_word(name) == word


@pytest.mark.parametrize("name", ["discovery.css", "newsletter.css", "test.js", "test_naming.py", "v.css", "favicon.svg"])
def test_banned_word_none(name):
    assert banned_word(name) is None


def test_screen_paths():
    assert screen_paths("orders-list") == ScreenPaths(
        route="app/routes/orders_list.py",
        template="app/templates/pages/orders-list.html",
        css="app/static/css/pages/orders-list.css",
        js="app/static/js/pages/orders-list.js",
        url="/orders-list",
        endpoint="orders_list",
    )


@pytest.mark.parametrize("screen", ["Orders", "orders_list", "orders list", "", "orders\n"])
def test_screen_paths_rejects_non_kebab(screen):
    with pytest.raises(ValueError):
        screen_paths(screen)
