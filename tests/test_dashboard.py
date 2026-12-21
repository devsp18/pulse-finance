"""Smoke test: the dashboard runs end to end for every scenario and driver override."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "dashboard" / "app.py")


@pytest.fixture
def app(tmp_path, monkeypatch):
    # Keep the test from writing data/pulse.db in the working tree.
    from storage import db

    monkeypatch.setattr(db, "DEFAULT_DB_PATH", tmp_path / "pulse.db")
    return AppTest.from_file(APP, default_timeout=120).run()


def test_renders_without_exceptions(app):
    assert not app.exception
    assert [t.label for t in app.tabs] == ["Overview", "Segments", "Sensitivity", "Scenarios", "Methodology"]


@pytest.mark.parametrize("scenario", ["upside", "downside", "base"])
def test_every_scenario_renders(app, scenario):
    app.segmented_control(key="scenario").set_value(scenario).run()
    assert not app.exception


def test_driver_override_and_reset(app):
    app.slider(key="adj_price").set_value(5.0).run()
    assert not app.exception
    assert any("custom drivers" in h.body for h in app.get("html") if hasattr(h, "body"))
    app.button[0].click().run()
    assert app.slider(key="adj_price").value == 0.0
    assert not app.exception
