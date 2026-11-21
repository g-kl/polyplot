import importlib
import sys
from pathlib import Path

import pytest

DEMO = Path(__file__).resolve().parents[1] / "examples" / "demo"
MODULES = ("figure", "panels", "data")


@pytest.fixture
def demo(monkeypatch):
    monkeypatch.syspath_prepend(str(DEMO))
    for m in MODULES:
        sys.modules.pop(m, None)
    yield importlib.import_module("figure")
    for m in MODULES:
        sys.modules.pop(m, None)


def test_demo_builds_clean(demo, tmp_path):
    r = demo.fig.build(tmp_path / "demo", quiet=True)
    flagged = [(f.level, f.where) for f in r.findings if f.level in ("error", "warn")]
    assert flagged == [("warn", "time_map")]          # kept on purpose: the overlay shows it
    assert [s.letter for s in r.plan.slots] == list("abcdefgh")
    assert r.plan.w == pytest.approx(6.5)
    assert {p.suffix for p in r.paths} == {".svg", ".pdf", ".png"}
