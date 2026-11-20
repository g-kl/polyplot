import matplotlib
import pytest

matplotlib.use("Agg")

from polyplot import palettes  # noqa: E402
from polyplot.panel import Panel  # noqa: E402


class Box(Panel):
    """A panel that only has a size; for geometry tests."""

    def draw(self, w, h, theme, path):
        raise AssertionError("geometry-only panel")


@pytest.fixture(autouse=True)
def _clean_palettes():
    palettes.clear_registry()
    yield
    palettes.clear_registry()


@pytest.fixture
def P():
    def make(name="p", w=None, h=None, **kw):
        return Box(name, w, h, **kw)
    return make
