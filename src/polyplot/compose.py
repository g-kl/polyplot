"""A master SVG built from nested panel SVGs placed in inches, with unique id namespaces."""
import re
import xml.etree.ElementTree as ET
from pathlib import Path

SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"
PT = 72.0
HREF = f"{{{XLINK_NS}}}href"

ET.register_namespace("", SVG_NS)
ET.register_namespace("xlink", XLINK_NS)

_URL = re.compile(r"url\(#([^)]+)\)")
_LEN = re.compile(r"^\s*([0-9.eE+-]+)\s*([a-z%]*)\s*$")
_PER_IN = {"pt": 72.0, "px": 96.0, "": 96.0, "in": 1.0, "mm": 25.4, "cm": 2.54, "pc": 6.0}


def q(tag):
    return f"{{{SVG_NS}}}{tag}"


def length_in(value) -> float:
    """An svg length attribute ("117pt", "300", "2in") in inches."""
    m = _LEN.match(str(value))
    if not m or m.group(2) not in _PER_IN:
        raise ValueError(f"unsupported svg length {value!r}")
    return float(m.group(1)) / _PER_IN[m.group(2)]


def native_size(root) -> tuple:
    """(width, height) in inches of a parsed svg root."""
    w, h = root.get("width"), root.get("height")
    if w is None or h is None or w.endswith("%") or h.endswith("%"):
        vb = root.get("viewBox")
        if not vb:
            raise ValueError("svg has neither width/height nor viewBox")
        _, _, vw, vh = (float(x) for x in vb.replace(",", " ").split())
        return vw / 96.0, vh / 96.0
    return length_in(w), length_in(h)


def prefix_ids(root, pre: str) -> None:
    """Namespace every id and every internal reference under ``root`` with ``pre``."""
    for el in root.iter():
        if "id" in el.attrib:
            el.set("id", pre + el.attrib["id"])
        for key in (HREF, "href"):
            h = el.get(key)
            if h and h.startswith("#"):
                el.set(key, "#" + pre + h[1:])
        for attr, val in list(el.attrib.items()):
            if "url(#" in val:
                el.set(attr, _URL.sub(lambda m: f"url(#{pre}{m.group(1)})", val))
        if el.tag == q("style") and el.text and "url(#" in el.text:
            el.text = _URL.sub(lambda m: f"url(#{pre}{m.group(1)})", el.text)


def parse(src):
    """An svg root element from a path, an svg string, or an element (copied)."""
    if isinstance(src, ET.Element):
        return ET.fromstring(ET.tostring(src))
    if isinstance(src, (str, Path)) and not str(src).lstrip().startswith("<"):
        return ET.parse(src).getroot()
    return ET.fromstring(src)


def fragment(xml: str):
    """Elements parsed from a snippet of svg markup written without a namespace."""
    if not xml:
        return []
    g = ET.fromstring(f'<g xmlns="{SVG_NS}" xmlns:xlink="{XLINK_NS}">{xml}</g>')
    return list(g)


class Master:
    """A page of fixed size in inches; children are placed with top-left origin, y down."""

    def __init__(self, w_in: float, h_in: float, background: str | None = "white"):
        self.w_in, self.h_in = w_in, h_in
        self.root = ET.Element(q("svg"), {
            "width": f"{w_in * PT:.2f}pt", "height": f"{h_in * PT:.2f}pt",
            "viewBox": f"0 0 {w_in * PT:.2f} {h_in * PT:.2f}", "version": "1.1"})
        if background:
            ET.SubElement(self.root, q("rect"), {
                "x": "0", "y": "0", "width": f"{w_in * PT:.2f}", "height": f"{h_in * PT:.2f}",
                "fill": background})
        self._n = 0

    def layer(self, name: str):
        return ET.SubElement(self.root, q("g"), {"id": name})

    def nest(self, src, x_in, y_in, w_in=None, h_in=None, parent=None):
        """Place an svg at (x, y) inches; its size defaults to the native one (no scaling)."""
        root = parse(src)
        for meta in root.findall(q("metadata")):
            root.remove(meta)
        nw, nh = native_size(root)
        if root.get("viewBox") is None:
            root.set("viewBox", f"0 0 {nw * 96.0:.4f} {nh * 96.0:.4f}")
        prefix_ids(root, f"p{self._n}_")
        self._n += 1
        root.set("x", f"{x_in * PT:.3f}")
        root.set("y", f"{y_in * PT:.3f}")
        root.set("width", f"{(nw if w_in is None else w_in) * PT:.3f}")
        root.set("height", f"{(nh if h_in is None else h_in) * PT:.3f}")
        (self.root if parent is None else parent).append(root)
        return root

    def add(self, xml, parent=None):
        """Append raw svg markup (pt coordinates) or an element."""
        target = self.root if parent is None else parent
        els = fragment(xml) if isinstance(xml, str) else [xml]
        for el in els:
            target.append(el)
        return els

    def tostring(self) -> bytes:
        return ET.tostring(self.root, xml_declaration=True, encoding="utf-8")

    def write(self, path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(self.tostring())
        return path
