#!/usr/bin/env python3
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from lxml import etree

SVG_NS = "http://www.w3.org/2000/svg"
INK_NS = "http://www.inkscape.org/namespaces/inkscape"
NSMAP = {None: SVG_NS, "inkscape": INK_NS}

ROOT_DIR = Path(__file__).resolve().parent.parent
SUBSET_PATH = ROOT_DIR / "assets" / "hugeicons_subset.json"
ESM_DIRS = [
    ROOT_DIR / ".tools" / "hugeicons" / "node_modules" / "@hugeicons" / "core-free-icons" / "dist" / "esm",
    Path("/tmp/hugeicons_pkg/package/dist/esm"),
]

_ARRAY_RE = re.compile(r"const\s+[A-Za-z0-9_]+\s*=\s*(\[[\s\S]*?\])\s*;", re.M)
_KEY_RE = re.compile(r'([,{]\s*)([A-Za-z_][A-Za-z0-9_]*)\s*:')
_ATTR_MAP = {
    "strokeLinecap": "stroke-linecap",
    "strokeLinejoin": "stroke-linejoin",
    "strokeWidth": "stroke-width",
    "strokeDasharray": "stroke-dasharray",
    "fillRule": "fill-rule",
    "clipRule": "clip-rule",
}


def _load_subset() -> dict[str, list[list[Any]]]:
    if not SUBSET_PATH.is_file():
        return {}
    payload = json.loads(SUBSET_PATH.read_text(encoding="utf-8"))
    icons = payload.get("icons", {})
    return icons if isinstance(icons, dict) else {}


_SUBSET = _load_subset()


def _find_icon_file(name: str) -> Path:
    stem = name if name.endswith(".js") else f"{name}.js"
    for base in ESM_DIRS:
        candidate = base / stem
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(f"Hugeicons icon not found: {name}")


def load_hugeicon_primitives(name: str) -> list[tuple[str, dict[str, str]]]:
    entry = _SUBSET.get(name)
    if entry is not None:
        return [(str(tag), {str(k): str(v) for k, v in dict(attrs).items() if k != "key"}) for tag, attrs in entry]
    text = _find_icon_file(name).read_text(encoding="utf-8")
    m = _ARRAY_RE.search(text)
    if not m:
        raise ValueError(f"Unable to parse Hugeicons array in {name}")
    raw_js = m.group(1)
    json_like = _KEY_RE.sub(r'\1"\2":', raw_js)
    parsed: list[list[Any]] = json.loads(json_like)
    primitives: list[tuple[str, dict[str, str]]] = []
    for entry in parsed:
        tag = str(entry[0])
        attrs = {str(k): str(v) for k, v in dict(entry[1]).items() if k != "key"}
        primitives.append((tag, attrs))
    return primitives


def emit_hugeicon(
    parent: etree._Element,
    name: str,
    *,
    stroke: str = "#1C1B19",
    stroke_width: float = 1.5,
    fill: str = "none",
    tx: float = 0.0,
    ty: float = 0.0,
    scale: float = 1.0,
) -> etree._Element:
    primitives = load_hugeicon_primitives(name)
    target = parent
    if tx != 0.0 or ty != 0.0 or scale != 1.0:
        parts = []
        if tx != 0.0 or ty != 0.0:
            parts.append(f"translate({tx:g} {ty:g})")
        if scale != 1.0:
            parts.append(f"scale({scale:g})")
        target = etree.SubElement(parent, f"{{{SVG_NS}}}g", attrib={"transform": " ".join(parts)})

    sw_str = f"{stroke_width:g}"
    for tag, raw_attrs in primitives:
        attrib: dict[str, str] = {}
        has_stroke = "stroke" in raw_attrs
        has_fill = "fill" in raw_attrs
        for k, v in raw_attrs.items():
            mapped_k = _ATTR_MAP.get(k, k)
            if mapped_k == "stroke":
                attrib["stroke"] = stroke if v == "currentColor" else v
            elif mapped_k == "fill":
                attrib["fill"] = stroke if v == "currentColor" else v
            elif mapped_k == "stroke-width":
                attrib["stroke-width"] = sw_str
            else:
                attrib[mapped_k] = v
        if has_stroke or not has_fill:
            attrib.setdefault("stroke", stroke)
            attrib.setdefault("stroke-width", sw_str)
            attrib.setdefault("stroke-linecap", "round")
            attrib.setdefault("stroke-linejoin", "round")
        if not has_fill:
            attrib["fill"] = fill
        attrib["shape-rendering"] = "geometricPrecision"
        etree.SubElement(target, f"{{{SVG_NS}}}{tag}", attrib=attrib)
    return target


def render_hugeicon_svg(
    name: str,
    *,
    size: int = 24,
    stroke: str = "#1C1B19",
    stroke_width: float = 1.5,
    fill: str = "none",
    padding: float = 0.0,
) -> bytes:
    root = etree.Element(
        f"{{{SVG_NS}}}svg",
        nsmap=NSMAP,
        attrib={
            "version": "1.1",
            "width": str(size),
            "height": str(size),
            "viewBox": "0 0 24 24",
            "shape-rendering": "geometricPrecision",
        },
    )
    if padding > 0.0:
        scale = (24.0 - 2.0 * padding) / 24.0
        emit_hugeicon(root, name, stroke=stroke, stroke_width=stroke_width, fill=fill, tx=padding, ty=padding, scale=scale)
    else:
        emit_hugeicon(root, name, stroke=stroke, stroke_width=stroke_width, fill=fill)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", pretty_print=True)
