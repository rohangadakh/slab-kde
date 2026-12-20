#!/usr/bin/env python3

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence
from lxml import etree

SVG_NS = "http://www.w3.org/2000/svg"
INKSCAPE_NS = "http://www.inkscape.org/namespaces/inkscape"
NSMAP = {None: SVG_NS, "inkscape": INKSCAPE_NS}
INKSCAPE_LABEL = f"{{{INKSCAPE_NS}}}label"


def req_int(value: int, name: str = "coord") -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"Expected int for {name}, got {type(value).__name__}: {value!r}")
    return value


@dataclass(frozen=True)
class LayerRect:
    x: int
    y: int
    w: int
    h: int
    fill: str

    def __post_init__(self) -> None:
        req_int(self.x, "LayerRect.x")
        req_int(self.y, "LayerRect.y")
        req_int(self.w, "LayerRect.w")
        req_int(self.h, "LayerRect.h")

    @property
    def x2(self) -> int:
        return self.x + self.w

    @property
    def y2(self) -> int:
        return self.y + self.h


@dataclass(frozen=True)
class NineSliceSpec:
    left: int
    top: int
    right: int
    bottom: int
    center_w: int = 32
    center_h: int = 32

    def __post_init__(self) -> None:
        for attr in ("left", "top", "right", "bottom", "center_w", "center_h"):
            val = req_int(getattr(self, attr), attr)
            if val <= 0:
                raise ValueError(f"NineSliceSpec.{attr} must be > 0, got {val}")

    @property
    def total_w(self) -> int:
        return self.left + self.center_w + self.right

    @property
    def total_h(self) -> int:
        return self.top + self.center_h + self.bottom


class SvgDocument:
    def __init__(self, width: int, height: int) -> None:
        self.width = req_int(width, "svg.width")
        self.height = req_int(height, "svg.height")
        self.root = etree.Element(
            f"{{{SVG_NS}}}svg",
            nsmap=NSMAP,
            attrib={
                "version": "1.1",
                "width": str(self.width),
                "height": str(self.height),
                "viewBox": f"0 0 {self.width} {self.height}",
                "shape-rendering": "geometricPrecision",
            },
        )

    @staticmethod
    def _tag_id(el: etree._Element, element_id: str) -> None:
        el.set("id", element_id)
        el.set(INKSCAPE_LABEL, f"#{element_id}")

    def add_group(self, element_id: str, parent: etree._Element | None = None) -> etree._Element:
        target = self.root if parent is None else parent
        g = etree.SubElement(target, f"{{{SVG_NS}}}g")
        self._tag_id(g, element_id)
        return g

    def add_rect(
        self,
        x: int,
        y: int,
        w: int,
        h: int,
        fill: str,
        *,
        rx: int = 0,
        ry: int = 0,
        element_id: str | None = None,
        fill_opacity: str | None = None,
        stroke_opacity: str | None = None,
        crisp: bool = True,
        parent: etree._Element | None = None,
    ) -> etree._Element:
        x = req_int(x, "rect.x")
        y = req_int(y, "rect.y")
        w = req_int(w, "rect.w")
        h = req_int(h, "rect.h")
        rx = req_int(rx, "rect.rx")
        ry = req_int(ry, "rect.ry")
        if w <= 0 or h <= 0:
            raise ValueError(f"Rect dimensions must be > 0, got {w}x{h}")
        target = self.root if parent is None else parent
        attrib = {
            "x": str(x),
            "y": str(y),
            "width": str(w),
            "height": str(h),
            "rx": str(rx),
            "ry": str(ry),
            "fill": fill,
        }
        if fill_opacity is not None:
            attrib["fill-opacity"] = fill_opacity
        if stroke_opacity is not None:
            attrib["stroke-opacity"] = stroke_opacity
        if crisp and rx == 0 and ry == 0:
            attrib["shape-rendering"] = "crispEdges"
        rect = etree.SubElement(target, f"{{{SVG_NS}}}rect", attrib=attrib)
        if element_id:
            self._tag_id(rect, element_id)
        return rect

    def add_path(
        self,
        d: str,
        *,
        fill: str = "none",
        fill_rule: str | None = None,
        stroke: str | None = None,
        stroke_width: int | None = None,
        stroke_linecap: str | None = None,
        stroke_linejoin: str | None = None,
        element_id: str | None = None,
        crisp: bool = False,
        geometric: bool = False,
        parent: etree._Element | None = None,
    ) -> etree._Element:
        target = self.root if parent is None else parent
        attrib = {"d": d, "fill": fill}
        if fill_rule is not None:
            attrib["fill-rule"] = fill_rule
        if stroke is not None:
            attrib["stroke"] = stroke
        if stroke_width is not None:
            attrib["stroke-width"] = str(req_int(stroke_width, "stroke-width"))
        if stroke_linecap is not None:
            attrib["stroke-linecap"] = stroke_linecap
        if stroke_linejoin is not None:
            attrib["stroke-linejoin"] = stroke_linejoin
        if crisp:
            attrib["shape-rendering"] = "crispEdges"
        elif geometric:
            attrib["shape-rendering"] = "geometricPrecision"
        p = etree.SubElement(target, f"{{{SVG_NS}}}path", attrib=attrib)
        if element_id:
            self._tag_id(p, element_id)
        return p

    def add_polygon_path(
        self,
        points: Sequence[tuple[int, int]],
        *,
        fill: str,
        element_id: str | None = None,
        crisp: bool = True,
        parent: etree._Element | None = None,
    ) -> etree._Element:
        pts = [(req_int(px, "poly.x"), req_int(py, "poly.y")) for px, py in points]
        d = "M " + " L ".join(f"{px},{py}" for px, py in pts) + " Z"
        return self.add_path(d, fill=fill, element_id=element_id, crisp=crisp, parent=parent)

    def add_hint_stretch_borders(self, x: int, y: int) -> etree._Element:
        return self.add_rect(
            x,
            y,
            1,
            1,
            "#ff00ff",
            element_id="hint-stretch-borders",
            fill_opacity="0",
        )

    def add_hint_rect(self, hint_id: str, x: int, y: int, w: int, h: int) -> etree._Element:
        x = req_int(x, "hint.x")
        y = req_int(y, "hint.y")
        w = req_int(w, "hint.w")
        h = req_int(h, "hint.h")
        if w == 0 and h > 0:
            return self.add_path(f"M {x},{y} v {h}", fill="none", element_id=hint_id)
        if h == 0 and w > 0:
            return self.add_path(f"M {x},{y} h {w}", fill="none", element_id=hint_id)
        return self.add_rect(x, y, w, h, "#ff00ff", element_id=hint_id, fill_opacity="0")

    def add_margins(
        self,
        prefix: str,
        x: int,
        y: int,
        top: int,
        right: int,
        bottom: int,
        left: int,
    ) -> None:
        pfx = f"{prefix}-" if prefix else ""
        self.add_hint_rect(f"{pfx}hint-top-margin", x, y, 4, top)
        self.add_hint_rect(f"{pfx}hint-bottom-margin", x + 6, y, 4, bottom)
        self.add_hint_rect(f"{pfx}hint-left-margin", x + 12, y, left, 4)
        self.add_hint_rect(f"{pfx}hint-right-margin", x + 12 + max(left, 2) + 4, y, right, 4)

    def to_bytes(self) -> bytes:
        return etree.tostring(
            self.root,
            xml_declaration=True,
            encoding="UTF-8",
            pretty_print=True,
        )


def _clip_rect(
    rect: LayerRect,
    cx0: int,
    cy0: int,
    cx1: int,
    cy1: int,
) -> tuple[int, int, int, int] | None:
    ix0 = max(rect.x, cx0)
    iy0 = max(rect.y, cy0)
    ix1 = min(rect.x2, cx1)
    iy1 = min(rect.y2, cy1)
    if ix1 <= ix0 or iy1 <= iy0:
        return None
    return (ix0, iy0, ix1 - ix0, iy1 - iy0)


class NineSliceBuilder:
    SLICE_NAMES = (
        ("topleft", 0, 0),
        ("top", 1, 0),
        ("topright", 2, 0),
        ("left", 0, 1),
        ("center", 1, 1),
        ("right", 2, 1),
        ("bottomleft", 0, 2),
        ("bottom", 1, 2),
        ("bottomright", 2, 2),
    )

    @classmethod
    def emit_from_layers(
        cls,
        doc: SvgDocument,
        prefix: str,
        ox: int,
        oy: int,
        spec: NineSliceSpec,
        layers: Sequence[LayerRect],
    ) -> None:
        ox = req_int(ox, "NineSlice.ox")
        oy = req_int(oy, "NineSlice.oy")
        pfx = f"{prefix}-" if prefix else ""

        xs = (0, spec.left, spec.left + spec.center_w, spec.total_w)
        ys = (0, spec.top, spec.top + spec.center_h, spec.total_h)

        for suffix, xi, yi in cls.SLICE_NAMES:
            cx0, cx1 = xs[xi], xs[xi + 1]
            cy0, cy1 = ys[yi], ys[yi + 1]
            cw = cx1 - cx0
            ch = cy1 - cy0
            slice_id = f"{pfx}{suffix}"

            clipped: list[tuple[int, int, int, int, str]] = []
            full_cover = False
            for layer in layers:
                res = _clip_rect(layer, cx0, cy0, cx1, cy1)
                if res is not None:
                    rx, ry, rw, rh = res
                    if rx == cx0 and ry == cy0 and rw == cw and rh == ch:
                        clipped = [(rx, ry, rw, rh, layer.fill)]
                        full_cover = True
                    else:
                        clipped.append((rx, ry, rw, rh, layer.fill))

            if len(clipped) == 1 and full_cover:
                rx, ry, rw, rh, fill = clipped[0]
                doc.add_rect(ox + rx, oy + ry, rw, rh, fill, element_id=slice_id)
            else:
                grp = doc.add_group(slice_id)
                if not full_cover:
                    doc.add_rect(
                        ox + cx0,
                        oy + cy0,
                        cw,
                        ch,
                        "#000000",
                        fill_opacity="0",
                        parent=grp,
                    )
                for rx, ry, rw, rh, fill in clipped:
                    doc.add_rect(ox + rx, oy + ry, rw, rh, fill, parent=grp)

    @classmethod
    def make_box_layers(
        cls,
        spec: NineSliceSpec,
        *,
        fill: str,
        border_color: str,
        border_widths: tuple[int, int, int, int],
        shadow: tuple[int, int, str] | None = None,
        shift: tuple[int, int] = (0, 0),
        outer_ring: tuple[int, str] | None = None,
        accent_bar: tuple[str, int, str] | None = None,
    ) -> list[LayerRect]:
        bl, bt, br, bb = (req_int(v, "border_w") for v in border_widths)
        sx, sy = req_int(shift[0], "shift_x"), req_int(shift[1], "shift_y")
        ring_w = req_int(outer_ring[0], "ring_w") if outer_ring else 0
        dx = req_int(shadow[0], "shadow_dx") if shadow else 0
        dy = req_int(shadow[1], "shadow_dy") if shadow else 0

        body_w = spec.total_w - dx - sx
        body_h = spec.total_h - dy - sy
        if body_w <= bl + br or body_h <= bt + bb:
            raise ValueError(f"Spec {spec} too small for borders/shadow/shift")

        layers: list[LayerRect] = []
        if shadow and (dx > 0 or dy > 0):
            layers.append(LayerRect(dx, dy, body_w, body_h, shadow[2]))

        if outer_ring and ring_w > 0:
            layers.append(LayerRect(sx, sy, body_w, body_h, outer_ring[1]))
            ix, iy = sx + ring_w, sy + ring_w
            iw, ih = body_w - 2 * ring_w, body_h - 2 * ring_w
            layers.append(LayerRect(ix, iy, iw, ih, border_color))
            fx, fy = ix + bl, iy + bt
            fw, fh = iw - bl - br, ih - bt - bb
            layers.append(LayerRect(fx, fy, fw, fh, fill))
        else:
            if bl > 0 or bt > 0 or br > 0 or bb > 0:
                layers.append(LayerRect(sx, sy, body_w, body_h, border_color))
            fx, fy = sx + bl, sy + bt
            fw, fh = body_w - bl - br, body_h - bt - bb
            layers.append(LayerRect(fx, fy, fw, fh, fill))

        if accent_bar:
            edge, thickness, accent_color = accent_bar
            thickness = req_int(thickness, "accent_thickness")
            if edge == "bottom":
                layers.append(LayerRect(fx, fy + fh - thickness, fw, thickness, accent_color))
            elif edge == "top":
                layers.append(LayerRect(fx, fy, fw, thickness, accent_color))
            elif edge == "left":
                layers.append(LayerRect(fx, fy, thickness, fh, accent_color))
            elif edge == "right":
                layers.append(LayerRect(fx + fw - thickness, fy, thickness, fh, accent_color))
            else:
                raise ValueError(f"Unsupported accent_bar edge: {edge}")

        return layers

    @classmethod
    def emit_shadow_band(
        cls,
        doc: SvgDocument,
        prefix: str,
        ox: int,
        oy: int,
        spec: NineSliceSpec,
        dx: int,
        dy: int,
        color: str,
    ) -> None:
        dx = req_int(dx, "shadow_dx")
        dy = req_int(dy, "shadow_dy")
        layers: list[LayerRect] = []
        if dx > 0:
            layers.append(LayerRect(spec.total_w - dx, dy, dx, spec.total_h - dy, color))
        if dy > 0:
            layers.append(LayerRect(dx, spec.total_h - dy, spec.total_w - dx, dy, color))
        cls.emit_from_layers(doc, prefix, ox, oy, spec, layers)


    @classmethod
    def _corner_subpath(
        cls,
        ox: int,
        oy: int,
        cx0: int,
        cy0: int,
        cx1: int,
        cy1: int,
        rad: int,
        xi: int,
        yi: int,
        clockwise: bool = True,
    ) -> str:
        dx0 = ox + cx0
        dy0 = oy + cy0
        dx1 = ox + cx1
        dy1 = oy + cy1
        r = max(0, min(rad, cx1 - cx0, cy1 - cy0))
        if r == 0:
            if clockwise:
                return f"M {dx0} {dy0} L {dx1} {dy0} L {dx1} {dy1} L {dx0} {dy1} Z"
            return f"M {dx0} {dy0} L {dx0} {dy1} L {dx1} {dy1} L {dx1} {dy0} Z"
        if xi == 0 and yi == 0:
            if clockwise:
                return (
                    f"M {dx0 + r} {dy0} L {dx1} {dy0} L {dx1} {dy1} "
                    f"L {dx0} {dy1} L {dx0} {dy0 + r} A {r} {r} 0 0 1 {dx0 + r} {dy0} Z"
                )
            return (
                f"M {dx0 + r} {dy0} A {r} {r} 0 0 0 {dx0} {dy0 + r} "
                f"L {dx0} {dy1} L {dx1} {dy1} L {dx1} {dy0} Z"
            )
        if xi == 2 and yi == 0:
            if clockwise:
                return (
                    f"M {dx0} {dy0} L {dx1 - r} {dy0} A {r} {r} 0 0 1 {dx1} {dy0 + r} "
                    f"L {dx1} {dy1} L {dx0} {dy1} Z"
                )
            return (
                f"M {dx0} {dy0} L {dx0} {dy1} L {dx1} {dy1} "
                f"L {dx1} {dy0 + r} A {r} {r} 0 0 0 {dx1 - r} {dy0} Z"
            )
        if xi == 0 and yi == 2:
            if clockwise:
                return (
                    f"M {dx0} {dy0} L {dx1} {dy0} L {dx1} {dy1} "
                    f"L {dx0 + r} {dy1} A {r} {r} 0 0 1 {dx0} {dy1 - r} Z"
                )
            return (
                f"M {dx0} {dy0} L {dx0} {dy1 - r} A {r} {r} 0 0 0 {dx0 + r} {dy1} "
                f"L {dx1} {dy1} L {dx1} {dy0} Z"
            )
        if clockwise:
            return (
                f"M {dx0} {dy0} L {dx1} {dy0} L {dx1} {dy1 - r} "
                f"A {r} {r} 0 0 1 {dx1 - r} {dy1} L {dx0} {dy1} Z"
            )
        return (
            f"M {dx0} {dy0} L {dx0} {dy1} L {dx1 - r} {dy1} "
            f"A {r} {r} 0 0 0 {dx1} {dy1 - r} L {dx1} {dy0} Z"
        )

    @classmethod
    def emit_rounded_rect_slice(
        cls,
        doc: SvgDocument,
        parent: etree._Element,
        ox: int,
        oy: int,
        sx0: int,
        sy0: int,
        sx1: int,
        sy1: int,
        rx0: int,
        ry0: int,
        rw: int,
        rh: int,
        rt: int,
        rb: int,
        color: str,
        xi: int,
        yi: int,
    ) -> None:
        if rw <= 0 or rh <= 0 or not color or color == "none":
            return
        rx1 = rx0 + rw
        ry1 = ry0 + rh
        cx0 = max(sx0, rx0)
        cy0 = max(sy0, ry0)
        cx1 = min(sx1, rx1)
        cy1 = min(sy1, ry1)
        if cx1 <= cx0 or cy1 <= cy0:
            return
        corner_top = (xi in (0, 2)) and (yi == 0)
        corner_bot = (xi in (0, 2)) and (yi == 2)
        if corner_top and rt > 0:
            if xi == 0 and rx0 >= sx0 and ry0 >= sy0:
                if rx0 + rt > sx1 or ry0 + rt > sy1:
                    raise ValueError(f"Rounded top-left corner ({rx0},{ry0},r={rt}) exceeds slice ({sx0}..{sx1},{sy0}..{sy1})")
                d = cls._corner_subpath(ox, oy, cx0, cy0, cx1, cy1, rt, xi, yi, clockwise=True)
                doc.add_path(d, fill=color, geometric=True, parent=parent)
                return
            if xi == 2 and rx1 <= sx1 and ry0 >= sy0:
                if rx1 - rt < sx0 or ry0 + rt > sy1:
                    raise ValueError(f"Rounded top-right corner ({rx1},{ry0},r={rt}) exceeds slice ({sx0}..{sx1},{sy0}..{sy1})")
                d = cls._corner_subpath(ox, oy, cx0, cy0, cx1, cy1, rt, xi, yi, clockwise=True)
                doc.add_path(d, fill=color, geometric=True, parent=parent)
                return
        if corner_bot and rb > 0:
            if xi == 0 and rx0 >= sx0 and ry1 <= sy1:
                if rx0 + rb > sx1 or ry1 - rb < sy0:
                    raise ValueError(f"Rounded bottom-left corner ({rx0},{ry1},r={rb}) exceeds slice ({sx0}..{sx1},{sy0}..{sy1})")
                d = cls._corner_subpath(ox, oy, cx0, cy0, cx1, cy1, rb, xi, yi, clockwise=True)
                doc.add_path(d, fill=color, geometric=True, parent=parent)
                return
            if xi == 2 and rx1 <= sx1 and ry1 <= sy1:
                if rx1 - rb < sx0 or ry1 - rb < sy0:
                    raise ValueError(f"Rounded bottom-right corner ({rx1},{ry1},r={rb}) exceeds slice ({sx0}..{sx1},{sy0}..{sy1})")
                d = cls._corner_subpath(ox, oy, cx0, cy0, cx1, cy1, rb, xi, yi, clockwise=True)
                doc.add_path(d, fill=color, geometric=True, parent=parent)
                return
        doc.add_rect(ox + cx0, oy + cy0, cx1 - cx0, cy1 - cy0, color, parent=parent)

    @classmethod
    def emit_rounded_ring_slice(
        cls,
        doc: SvgDocument,
        parent: etree._Element,
        ox: int,
        oy: int,
        sx0: int,
        sy0: int,
        sx1: int,
        sy1: int,
        rx0: int,
        ry0: int,
        rw: int,
        rh: int,
        rt: int,
        rb: int,
        bw: int,
        border_color: str,
        xi: int,
        yi: int,
    ) -> None:
        if rw <= 0 or rh <= 0 or bw <= 0 or not border_color or border_color == "none":
            return
        fx0, fy0, fw, fh = rx0 + bw, ry0 + bw, rw - 2 * bw, rh - 2 * bw
        if fw <= 0 or fh <= 0:
            cls.emit_rounded_rect_slice(
                doc, parent, ox, oy, sx0, sy0, sx1, sy1,
                rx0, ry0, rw, rh, rt, rb, border_color, xi, yi,
            )
            return
        ux0, uy0 = max(sx0, rx0), max(sy0, ry0)
        ux1, uy1 = min(sx1, rx0 + rw), min(sy1, ry0 + rh)
        if ux1 <= ux0 or uy1 <= uy0:
            return
        ix0, iy0 = max(sx0, fx0), max(sy0, fy0)
        ix1, iy1 = min(sx1, fx0 + fw), min(sy1, fy0 + fh)
        has_inner = ix1 > ix0 and iy1 > iy0
        is_corner = xi in (0, 2) and yi in (0, 2)
        rad = rt if yi == 0 else rb
        if is_corner and rad > 0 and has_inner:
            frad = max(0, rad - bw)
            outer_d = cls._corner_subpath(ox, oy, ux0, uy0, ux1, uy1, rad, xi, yi, clockwise=True)
            inner_d = cls._corner_subpath(ox, oy, ix0, iy0, ix1, iy1, frad, xi, yi, clockwise=False)
            doc.add_path(f"{outer_d} {inner_d}", fill=border_color, fill_rule="evenodd", geometric=True, parent=parent)
            return
        if not has_inner:
            cls.emit_rounded_rect_slice(
                doc, parent, ox, oy, sx0, sy0, sx1, sy1,
                rx0, ry0, rw, rh, rt, rb, border_color, xi, yi,
            )
            return
        if iy0 > uy0:
            doc.add_rect(ox + ux0, oy + uy0, ux1 - ux0, iy0 - uy0, border_color, parent=parent)
        if uy1 > iy1:
            doc.add_rect(ox + ux0, oy + iy1, ux1 - ux0, uy1 - iy1, border_color, parent=parent)
        mid_y0 = max(uy0, iy0)
        mid_y1 = min(uy1, iy1)
        if mid_y1 > mid_y0:
            if ix0 > ux0:
                doc.add_rect(ox + ux0, oy + mid_y0, ix0 - ux0, mid_y1 - mid_y0, border_color, parent=parent)
            if ux1 > ix1:
                doc.add_rect(ox + ix1, oy + mid_y0, ux1 - ix1, mid_y1 - mid_y0, border_color, parent=parent)

    @classmethod
    def emit_rounded_box(
        cls,
        doc: SvgDocument,
        prefix: str,
        ox: int,
        oy: int,
        spec: NineSliceSpec,
        *,
        fill: str,
        border_color: str,
        border_w: int,
        radius: int,
        shadow: tuple[int, int, str] | None = None,
        shift: tuple[int, int] = (0, 0),
        inset: tuple[int, int] = (0, 0),
        inset_sides: tuple[int, int, int, int] | None = None,
        round_top: bool = True,
        round_bottom: bool = True,
        separator: tuple[int, str] | None = None,
        separator_inset_x: int = 0,
        accent_bar: tuple[str, int, int, str] | None = None,
        outer_ring: tuple[int, str] | None = None,
        transparent_center: bool = False,
        parent_group: etree._Element | None = None,
    ) -> None:
        ox = req_int(ox, "rbox.ox")
        oy = req_int(oy, "rbox.oy")
        dx = req_int(shadow[0], "rbox.dx") if shadow else 0
        dy = req_int(shadow[1], "rbox.dy") if shadow else 0
        sx, sy = req_int(shift[0], "rbox.sx"), req_int(shift[1], "rbox.sy")
        if inset_sides is not None:
            il, it, ir, ib = (req_int(v, "rbox.inset_side") for v in inset_sides)
        else:
            ix, iy = req_int(inset[0], "rbox.ix"), req_int(inset[1], "rbox.iy")
            il, it, ir, ib = ix, iy, ix, iy
        body_w = spec.total_w - max(dx, sx) - sx - il - ir if shadow and sx else spec.total_w - dx - sx - il - ir
        body_h = spec.total_h - dy - sy - it - ib
        bx0 = sx + il
        by0 = sy + it
        pfx = f"{prefix}-" if prefix else ""

        xs = (0, spec.left, spec.left + spec.center_w, spec.total_w)
        ys = (0, spec.top, spec.top + spec.center_h, spec.total_h)
        rt = radius if round_top else 0
        rb = radius if round_bottom else 0

        for suffix, xi, yi in cls.SLICE_NAMES:
            cx0, cx1 = xs[xi], xs[xi + 1]
            cy0, cy1 = ys[yi], ys[yi + 1]
            cw = cx1 - cx0
            ch = cy1 - cy0
            slice_id = f"{pfx}{suffix}"
            grp = doc.add_group(slice_id, parent=parent_group)
            doc.add_rect(ox + cx0, oy + cy0, cw, ch, "#000000", fill_opacity="0", parent=grp)

            if shadow and (dx > 0 or dy > 0):
                cls.emit_rounded_rect_slice(
                    doc, grp, ox, oy, cx0, cy0, cx1, cy1,
                    bx0 + dx, by0 + dy, body_w, body_h, rt, rb, shadow[2], xi, yi,
                )

            if outer_ring is not None:
                rw, rcol = outer_ring
                cls.emit_rounded_ring_slice(
                    doc, grp, ox, oy, cx0, cy0, cx1, cy1,
                    bx0, by0, body_w, body_h, rt, rb, rw + 1, rcol, xi, yi,
                )
                in_x, in_y, in_w, in_h = bx0 + rw, by0 + rw, body_w - 2 * rw, body_h - 2 * rw
                irt = max(0, rt - rw)
                irb = max(0, rb - rw)
            else:
                in_x, in_y, in_w, in_h = bx0, by0, body_w, body_h
                irt, irb = rt, rb

            fx = in_x + border_w
            fy = in_y + border_w
            fw = in_w - 2 * border_w
            fh = in_h - 2 * border_w
            frt = max(0, irt - border_w)
            frb = max(0, irb - border_w)
            has_fill = (not transparent_center) and fw > 0 and fh > 0
            has_border = border_w > 0 and border_color and border_color != "none"
            if has_border and border_w >= 2 and fw > 0 and fh > 0:
                if has_fill:
                    cls.emit_rounded_rect_slice(
                        doc, grp, ox, oy, cx0, cy0, cx1, cy1,
                        fx - 1, fy - 1, fw + 2, fh + 2,
                        min(irt, frt + 1) if rt > 0 else 0,
                        min(irb, frb + 1) if rb > 0 else 0,
                        fill, xi, yi,
                    )
                cls.emit_rounded_ring_slice(
                    doc, grp, ox, oy, cx0, cy0, cx1, cy1,
                    in_x, in_y, in_w, in_h, irt, irb, border_w, border_color, xi, yi,
                )
            else:
                if has_border:
                    cls.emit_rounded_rect_slice(
                        doc, grp, ox, oy, cx0, cy0, cx1, cy1,
                        in_x, in_y, in_w, in_h, irt, irb, border_color, xi, yi,
                    )
                if has_fill:
                    cls.emit_rounded_rect_slice(
                        doc, grp, ox, oy, cx0, cy0, cx1, cy1,
                        fx, fy, fw, fh, frt, frb, fill, xi, yi,
                    )

            if separator is not None:
                sep_y, sep_col = separator
                sep_left = bx0 + separator_inset_x
                sep_right = bx0 + body_w - separator_inset_x
                rx0, ry0, rx1, ry1 = max(cx0, sep_left), max(cy0, sep_y), min(cx1, sep_right), min(cy1, sep_y + max(border_w, 2))
                if rx1 > rx0 and ry1 > ry0:
                    doc.add_rect(ox + rx0, oy + ry0, rx1 - rx0, ry1 - ry0, sep_col, parent=grp)

            if accent_bar is not None:
                edge, bar_len, bar_thick, acol = accent_bar
                if edge == "bottom":
                    ax0 = bx0 + (body_w - min(bar_len, max(1, fw))) // 2
                    ay0 = by0 + body_h - border_w - bar_thick
                    aw, ah = min(bar_len, max(1, fw)), bar_thick
                elif edge == "top":
                    ax0 = bx0 + (body_w - min(bar_len, max(1, fw))) // 2
                    ay0 = by0 + border_w
                    aw, ah = min(bar_len, max(1, fw)), bar_thick
                elif edge == "left":
                    ax0 = bx0 + border_w
                    ay0 = by0 + (body_h - min(bar_len, max(1, fh))) // 2
                    aw, ah = bar_thick, min(bar_len, max(1, fh))
                else:
                    ax0 = bx0 + body_w - border_w - bar_thick
                    ay0 = by0 + (body_h - min(bar_len, max(1, fh))) // 2
                    aw, ah = bar_thick, min(bar_len, max(1, fh))
                ix0, iy0, ix1, iy1 = max(cx0, ax0), max(cy0, ay0), min(cx1, ax0 + aw), min(cy1, ay0 + ah)
                if ix1 > ix0 and iy1 > iy0:
                    doc.add_rect(ox + ix0, oy + iy0, ix1 - ix0, iy1 - iy0, acol, parent=grp)


def aurorae_button_ring_path(x: int, y: int, size: int, bw: int, r: int) -> str:
    r = max(0, min(r, size // 2))
    ir = max(0, r - bw)
    x0, y0, x1, y1 = x, y, x + size, y + size
    ix0, iy0, ix1, iy1 = x + bw, y + bw, x + size - bw, y + size - bw
    if r == 0:
        outer = f"M {x0} {y0} L {x1} {y0} L {x1} {y1} L {x0} {y1} Z"
    else:
        outer = (
            f"M {x0 + r} {y0} L {x1 - r} {y0} A {r} {r} 0 0 1 {x1} {y0 + r} "
            f"L {x1} {y1 - r} A {r} {r} 0 0 1 {x1 - r} {y1} "
            f"L {x0 + r} {y1} A {r} {r} 0 0 1 {x0} {y1 - r} "
            f"L {x0} {y0 + r} A {r} {r} 0 0 1 {x0 + r} {y0} Z"
        )
    if ir == 0:
        inner = f"M {ix0} {iy0} L {ix0} {iy1} L {ix1} {iy1} L {ix1} {iy0} Z"
    else:
        inner = (
            f"M {ix0 + ir} {iy0} A {ir} {ir} 0 0 0 {ix0} {iy0 + ir} "
            f"L {ix0} {iy1 - ir} A {ir} {ir} 0 0 0 {ix0 + ir} {iy1} "
            f"L {ix1 - ir} {iy1} A {ir} {ir} 0 0 0 {ix1} {iy1 - ir} "
            f"L {ix1} {iy0 + ir} A {ir} {ir} 0 0 0 {ix1 - ir} {iy0} Z"
        )
    return f"{outer} {inner}"


def make_aurorae_button_frame(
    doc: SvgDocument,
    state_id: str,
    ox: int,
    oy: int,
    *,
    size: int = 22,
    fill: str,
    border_color: str,
    border_w: int = 2,
    radius: int = 6,
    shadow: tuple[int, int, str] | None = None,
    pressed: bool = False,
    glyph_fn=None,
    glyph_color: str = "#1C1B19",
) -> None:
    size = req_int(size, "btn.size")
    border_w = req_int(border_w, "btn.border_w")
    grp = doc.add_group(state_id)
    doc.add_rect(ox, oy, size, size, "#000000", fill_opacity="0", parent=grp)

    body_size = size - 2
    bx = ox + (2 if pressed else 1)
    by = oy + (2 if pressed else 1)

    if shadow and not pressed:
        doc.add_rect(ox + 1 + shadow[0], oy + 1 + shadow[1], body_size, body_size, shadow[2], rx=radius, ry=radius, crisp=False, parent=grp)

    inner_r = max(0, radius - border_w)
    if border_w >= 2:
        ext_r = min(radius, inner_r + 1)
        doc.add_rect(
            bx + border_w - 1,
            by + border_w - 1,
            body_size - 2 * border_w + 2,
            body_size - 2 * border_w + 2,
            fill,
            rx=ext_r,
            ry=ext_r,
            crisp=False,
            parent=grp,
        )
        doc.add_path(
            aurorae_button_ring_path(bx, by, body_size, border_w, radius),
            fill=border_color,
            fill_rule="evenodd",
            geometric=True,
            parent=grp,
        )
    else:
        doc.add_rect(bx, by, body_size, body_size, border_color, rx=radius, ry=radius, crisp=False, parent=grp)
        doc.add_rect(
            bx + border_w,
            by + border_w,
            body_size - 2 * border_w,
            body_size - 2 * border_w,
            fill,
            rx=inner_r,
            ry=inner_r,
            crisp=False,
            parent=grp,
        )

    if glyph_fn is not None:
        glyph_fn(doc, grp, bx, by, body_size, glyph_color)
