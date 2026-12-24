from foundry.config import FoundryConfig, StateConfig, find_project_root, load_config


def test_load_config_defaults(tmp_path):
    (tmp_path / "foundry.toml").write_text('[foundry]\napp_name="Demo"\ntemplate_version=1\n')
    cfg = load_config(tmp_path)
    assert cfg.viewports == [(1024, 700), (1440, 900), (1920, 1080)]
    assert cfg.scenarios == ["empty", "one", "many", "messy"] and cfg.engines == ["chromium"]


def test_load_config_all_tables(tmp_path):
    (tmp_path / "foundry.toml").write_text(
        '[foundry]\napp_name="Demo"\ntemplate_version=1\nport=5050\npages=["/", "/items"]\n'
        '[check]\nviewports=["800x600"]\nscenarios=["one"]\nengines=["firefox"]\n'
        'alignment_tolerance_px=4\nmin_hit_target_px=30\nmin_contrast=7.0\nfilter_required_rows=10\n'
        '[review]\nfail_on="error"\nmax_total_tokens=1000\n'
        '[[states]]\npage="/items"\nname="dialog-open"\nsteps=[{click="#add"}]\n'
    )
    cfg = load_config(tmp_path)
    assert isinstance(cfg, FoundryConfig)
    assert cfg.root == tmp_path and cfg.app_name == "Demo" and cfg.template_version == 1
    assert cfg.port == 5050 and cfg.pages == ["/", "/items"]
    assert cfg.viewports == [(800, 600)] and cfg.scenarios == ["one"] and cfg.engines == ["firefox"]
    assert (cfg.alignment_tolerance_px, cfg.min_hit_target_px) == (4, 30)
    assert cfg.min_contrast == 7.0 and cfg.filter_required_rows == 10
    assert cfg.review_fail_on == "error" and cfg.review_max_total_tokens == 1000
    assert cfg.states == [StateConfig(page="/items", name="dialog-open", steps=[{"click": "#add"}])]


def test_load_config_tolerates_crlf(tmp_path):
    (tmp_path / "foundry.toml").write_bytes(b'[foundry]\r\napp_name="Demo"\r\ntemplate_version=1\r\n')
    assert load_config(tmp_path).app_name == "Demo"


def test_find_project_root_walks_up(tmp_path):
    (tmp_path / "foundry.toml").write_text('[foundry]\napp_name="D"\ntemplate_version=1\n')
    (tmp_path / "a" / "b").mkdir(parents=True)
    assert find_project_root(tmp_path / "a" / "b") == tmp_path


def test_find_project_root_none(tmp_path):
    assert find_project_root(tmp_path) is None
