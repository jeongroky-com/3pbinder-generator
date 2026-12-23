"""Low-level ReportLab drawing primitives, font registration, coordinate helpers,
geometric cover medallions, and the 18-tab persistent 3P Binder navigation frame.

Exact page dimensions match the original iPad 3P Binder PDF: 442.2 x 615.12 pt.
"""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from reportlab.lib.colors import Color, HexColor, white
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from core.editions import EditionSpec

# Exact original 3P Binder (iPad) PDF page geometry in points
PAGE_W = 442.20
PAGE_H = 615.12

# Main sheet interior boundary (leaving top tabs y:0..21 & right tabs x:416.8..442.2)
SHEET_LEFT = 0.0
SHEET_TOP = 20.8
SHEET_RIGHT = 416.8
SHEET_BOTTOM = PAGE_H
CONTENT_L = 22.0
CONTENT_R = 398.0

FONT_SANS = "KR-Sans"
FONT_SANS_BOLD = "KR-Sans-Bold"
FONT_SERIF = "KR-Serif"
FONT_SERIF_BOLD = "KR-Serif-Bold"

_FONTS_REGISTERED = False


def resource_base_dir() -> Path:
    """Resolves bundled assets cleanly both in source mode and PyInstaller .app/.exe mode."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return Path(meipass)
    return Path(__file__).resolve().parent.parent


def ensure_fonts_registered() -> None:
    global _FONTS_REGISTERED
    if _FONTS_REGISTERED:
        return
    fonts_dir = resource_base_dir() / "assets" / "fonts"
    mapping = [
        (FONT_SANS, fonts_dir / "NanumGothic-Regular.ttf"),
        (FONT_SANS_BOLD, fonts_dir / "NanumGothic-Bold.ttf"),
        (FONT_SERIF, fonts_dir / "GowunBatang-Regular.ttf"),
        (FONT_SERIF_BOLD, fonts_dir / "GowunBatang-Bold.ttf"),
    ]
    for name, path in mapping:
        if not path.exists():
            raise FileNotFoundError(f"필수 한글 폰트 파일이 없습니다: {path}")
        pdfmetrics.registerFont(TTFont(name, str(path)))
    _FONTS_REGISTERED = True


def ty(y_top: float) -> float:
    """Converts top-down Y coordinate (0 at page top) to ReportLab bottom-up Y."""
    return PAGE_H - y_top


def trect(x0: float, y0_top: float, x1: float, y1_top: float) -> Tuple[float, float, float, float]:
    """Converts top-down rect (x0, y0, x1, y1) to ReportLab (x0, y_bottom, x1, y_top)."""
    return (x0, PAGE_H - y1_top, x1, PAGE_H - y0_top)


def hex_alpha(hex_str: str, alpha: float = 1.0) -> Color:
    c = HexColor(hex_str)
    return Color(c.red, c.green, c.blue, alpha=alpha)


def add_internal_link(c: Canvas, dest: str, x0: float, y0_top: float, x1: float, y1_top: float) -> None:
    c.linkRect("", dest, trect(x0, y0_top, x1, y1_top), relative=0, thickness=0, Border="[0 0 0]")


def draw_text_top(
    c: Canvas,
    x: float,
    y_top: float,
    text: str,
    font: str = FONT_SANS,
    size: float = 8.0,
    color: str = "#2F3136",
    align: str = "left",
) -> None:
    """Draws text positioned by top-down baseline y_top."""
    c.saveState()
    c.setFont(font, size)
    c.setFillColor(HexColor(color))
    yb = ty(y_top)
    if align == "center":
        c.drawCentredString(x, yb, text)
    elif align == "right":
        c.drawRightString(x, yb, text)
    else:
        c.drawString(x, yb, text)
    c.restoreState()


def draw_rect_top(
    c: Canvas,
    x: float,
    y_top: float,
    w: float,
    h: float,
    fill: Optional[str] = None,
    stroke: Optional[str] = None,
    stroke_w: float = 0.5,
    radius: float = 0.0,
    fill_alpha: float = 1.0,
    dash: Optional[List[float]] = None,
) -> None:
    c.saveState()
    if dash:
        c.setDash(dash)
    if fill:
        c.setFillColor(hex_alpha(fill, fill_alpha))
    if stroke:
        c.setStrokeColor(HexColor(stroke))
        c.setLineWidth(stroke_w)
    yb = PAGE_H - y_top - h
    if radius > 0:
        c.roundRect(x, yb, w, h, radius, stroke=1 if stroke else 0, fill=1 if fill else 0)
    else:
        c.rect(x, yb, w, h, stroke=1 if stroke else 0, fill=1 if fill else 0)
    c.restoreState()


def draw_line_top(
    c: Canvas,
    x1: float,
    y1_top: float,
    x2: float,
    y2_top: float,
    color: str = "#C7CCD4",
    width: float = 0.45,
    dash: Optional[List[float]] = None,
) -> None:
    c.saveState()
    c.setStrokeColor(HexColor(color))
    c.setLineWidth(width)
    if dash:
        c.setDash(dash)
    c.line(x1, ty(y1_top), x2, ty(y2_top))
    c.restoreState()


def draw_vertical_ko_text(
    c: Canvas,
    cx: float,
    y_top_center: float,
    text: str,
    font: str = FONT_SANS_BOLD,
    size: float = 7.4,
    color: str = "#FFFFFF",
) -> None:
    """Draws crisp upright vertical Korean text inside right-side index tabs (zero clipping)."""
    chars = list(text)
    if not chars:
        return
    # Tight vertical step so 4~5 characters sit comfortably inside 63.4pt tab height
    step = 8.4 if len(chars) <= 4 else 7.4
    if len(chars) >= 5:
        size = min(size, 6.8)
    total_h = (len(chars) - 1) * step
    start_y_top = y_top_center - total_h / 2.0 + size * 0.34
    c.saveState()
    c.setFont(font, size)
    c.setFillColor(HexColor(color))
    for idx, ch in enumerate(chars):
        cy_top = start_y_top + idx * step
        if ch == "·":
            c.drawCentredString(cx, ty(cy_top - 0.5), "·")
        else:
            c.drawCentredString(cx, ty(cy_top), ch)
    c.restoreState()


def _draw_trapezoid_top_tab(
    c: Canvas, x0: float, x1: float, y0_top: float, y1_top: float, fill: str, stroke: str
) -> None:
    """Draws the iconic curved-shoulder top tab from the original 3P Binder."""
    inset = 4.2
    p = c.beginPath()
    p.moveTo(x0, ty(y1_top))
    p.lineTo(x0 + inset, ty(y0_top + 2.5))
    p.curveTo(x0 + inset + 0.5, ty(y0_top), x0 + inset + 3.5, ty(y0_top), x0 + inset + 5.5, ty(y0_top))
    p.lineTo(x1 - inset - 5.5, ty(y0_top))
    p.curveTo(x1 - inset - 3.5, ty(y0_top), x1 - inset - 0.5, ty(y0_top), x1 - inset, ty(y0_top + 2.5))
    p.lineTo(x1, ty(y1_top))
    p.close()
    c.saveState()
    c.setFillColor(HexColor(fill))
    c.setStrokeColor(HexColor(stroke))
    c.setLineWidth(0.55)
    c.drawPath(p, fill=1, stroke=1)
    c.restoreState()


def _draw_trapezoid_right_tab(
    c: Canvas, x0: float, x1: float, y0_top: float, y1_top: float, fill: str, stroke: str
) -> None:
    """Draws the iconic angled-shoulder right vertical tab from the original 3P Binder."""
    inset = 4.2
    p = c.beginPath()
    p.moveTo(x0, ty(y0_top))
    p.lineTo(x1 - 3.0, ty(y0_top + inset))
    p.curveTo(x1, ty(y0_top + inset + 0.8), x1, ty(y0_top + inset + 3.5), x1, ty(y0_top + inset + 6.0))
    p.lineTo(x1, ty(y1_top - inset - 6.0))
    p.curveTo(x1, ty(y1_top - inset - 3.5), x1, ty(y1_top - inset - 0.8), x1 - 3.0, ty(y1_top - inset))
    p.lineTo(x0, ty(y1_top))
    p.close()
    c.saveState()
    c.setFillColor(HexColor(fill))
    c.setStrokeColor(HexColor(stroke))
    c.setLineWidth(0.55)
    c.drawPath(p, fill=1, stroke=1)
    c.restoreState()


def draw_binder_chrome(
    c: Canvas,
    edition: EditionSpec,
    year: int,
    dest_map: Dict[str, str],
    active_top_idx: Optional[int] = None,
    active_life_idx: Optional[int] = None,
    all_life_colored: bool = False,
    menu_active: bool = False,
    calendar_active: bool = False,
    sheet_bg: str = "#FFFFFF",
    owner_footer: str = "",
) -> None:
    """Renders the full 3P Binder frame + all 18 persistent clickable hyperlinks on EVERY page."""
    # Page margin background (outer tab gutter = pure white)
    c.saveState()
    c.setFillColor(white)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
    c.restoreState()

    # Main sheet background
    draw_rect_top(c, 0.0, SHEET_TOP, SHEET_RIGHT, PAGE_H - SHEET_TOP, fill=sheet_bg)

    # 1) Top 8 Work/Ministry/Study Tabs (exact original coordinates: x=9.5..410.5, y=3.0..20.8)
    tab_x0 = 9.5
    tab_gap = 0.8
    tab_w = (410.5 - tab_x0 - 7 * tab_gap) / 8.0
    for i, tab in enumerate(edition.top_tabs):
        tx0 = tab_x0 + i * (tab_w + tab_gap)
        tx1 = tx0 + tab_w
        is_active = active_top_idx == i
        fill = tab.color if is_active else "#FFFFFF"
        text_col = "#FFFFFF" if is_active else "#2C2E33"
        border_col = tab.color if is_active else "#A4A9B1"
        _draw_trapezoid_top_tab(c, tx0, tx1, 3.0, SHEET_TOP, fill, border_col)
        font_sz = 6.7 if len(tab.label) <= 4 else 6.1
        draw_text_top(
            c,
            (tx0 + tx1) / 2.0,
            14.3,
            tab.label,
            font=FONT_SANS_BOLD,
            size=font_sz,
            color=text_col,
            align="center",
        )
        add_internal_link(c, dest_map[f"top_{i}"], tx0, 2.5, tx1, SHEET_TOP)

    # Subtle separator line along sheet top & sheet right
    draw_line_top(c, 0.0, SHEET_TOP, SHEET_RIGHT, SHEET_TOP, color="#B2B7BF", width=0.5)
    draw_line_top(c, SHEET_RIGHT, SHEET_TOP, SHEET_RIGHT, PAGE_H, color="#B2B7BF", width=0.5)

    # 2) Top-Right Quick Icons: ≡ MENU (y=20..36) & 📅 YYYY (y=43..62)
    menu_col = edition.menu_life_accent if menu_active else "#2E3238"
    for row_y in (23.0, 28.0, 33.0):
        draw_line_top(c, 421.8, row_y, 437.2, row_y, color=menu_col, width=1.45)
    add_internal_link(c, dest_map["menu"], 419.0, 19.0, 440.0, 37.5)

    # Calendar mini-icon showing exact dynamic year (e.g. 2027)
    cal_border = edition.menu_life_accent if calendar_active else "#2E3238"
    cal_fill = edition.menu_life_accent if calendar_active else "#FFFFFF"
    cal_txt = "#FFFFFF" if calendar_active else "#22252A"
    draw_rect_top(c, 421.5, 45.2, 16.0, 15.2, fill=cal_fill, stroke=cal_border, stroke_w=1.0, radius=1.6)
    draw_rect_top(c, 421.5, 45.2, 16.0, 3.6, fill=cal_border)
    for ring_x in (424.5, 427.8, 431.2, 434.5):
        draw_line_top(c, ring_x, 43.4, ring_x, 46.2, color=cal_border, width=0.9)
    draw_text_top(c, 429.5, 56.8, str(year), font=FONT_SANS_BOLD, size=5.8, color=cal_txt, align="center")
    add_internal_link(c, dest_map["yearly_cal"], 419.0, 42.0, 440.0, 63.0)

    # 3) Right 8 Vertical Life Tabs (exact original coordinates: y=71.3..583.9, h=63.4pt each)
    life_y0 = 71.3
    life_h = 63.4
    life_gap = 0.7
    for i, tab in enumerate(edition.life_tabs):
        ly0 = life_y0 + i * (life_h + life_gap)
        ly1 = ly0 + life_h
        is_active = active_life_idx == i
        filled = is_active or all_life_colored
        fill = tab.color if filled else "#FFFFFF"
        border = tab.color if filled else "#A4A9B1"
        txt_col = "#FFFFFF" if filled else "#22252A"
        _draw_trapezoid_right_tab(c, SHEET_RIGHT, 438.4, ly0, ly1, fill, border)
        draw_vertical_ko_text(c, 427.4, (ly0 + ly1) / 2.0, tab.label, size=7.5, color=txt_col)
        add_internal_link(c, dest_map[f"life_{i}"], SHEET_RIGHT, ly0, 439.5, ly1)

    # Subtle bottom-right owner watermark (matches original "나는 이 바인더의 저자 OOO 입니다.")
    if owner_footer:
        is_dark = sheet_bg.upper() in ("#233247", "#4E4C52", "#9B566C", "#5E4A75")
        foot_col = "#C5CCD6" if is_dark else "#9CA2AC"
        draw_text_top(c, 396.0, 606.5, owner_footer, font=FONT_SANS, size=5.4, color=foot_col, align="right")


def draw_3p_emblem(c: Canvas, cx: float, y_top: float, color: str = "#FFFFFF", scale: float = 1.0) -> None:
    """Draws a crisp vector triple-ring emblem + 'Professional · Performance · Process'."""
    c.saveState()
    c.setStrokeColor(HexColor(color))
    c.setLineWidth(1.0 * scale)
    r = 3.8 * scale
    cy = ty(y_top)
    for dx in (-4.4 * scale, 0.0, 4.4 * scale):
        c.circle(cx + dx, cy, r, stroke=1, fill=0)
    c.setFont(FONT_SERIF_BOLD, 4.4 * scale)
    c.setFillColor(HexColor(color))
    c.drawCentredString(cx, cy - 8.5 * scale, "Professional · Performance · Process")
    c.restoreState()


def draw_geometric_medallion(
    c: Canvas, cx: float, cy_top: float, radius: float, kind: int, color: str, alpha: float = 0.55
) -> None:
    """Draws refined vector geometric medallions inspired by the original 3P Binder covers."""
    c.saveState()
    col = hex_alpha(color, alpha)
    c.setStrokeColor(col)
    c.setFillColor(col)
    cy = ty(cy_top)
    k = kind % 8
    if k == 0:
        # Concentric circles
        c.setLineWidth(1.0)
        for frac in (1.0, 0.72, 0.44, 0.18):
            c.circle(cx, cy, radius * frac, stroke=1, fill=0)
    elif k == 1:
        # Radial sunburst rays
        c.setLineWidth(0.55)
        for deg in range(0, 360, 15):
            rad = math.radians(deg)
            c.line(
                cx + math.cos(rad) * radius * 0.22,
                cy + math.sin(rad) * radius * 0.22,
                cx + math.cos(rad) * radius,
                cy + math.sin(rad) * radius,
            )
    elif k == 2:
        # Dotted matrix inside circle
        step = radius * 0.42
        for ix in (-2, -1, 0, 1, 2):
            for iy in (-2, -1, 0, 1, 2):
                dx, dy = ix * step, iy * step
                if math.hypot(dx, dy) <= radius * 0.92:
                    c.circle(cx + dx, cy + dy, radius * 0.11, stroke=0, fill=1)
    elif k == 3:
        # Crosshair weave grid inside circle
        c.setLineWidth(0.7)
        step = radius * 0.42
        for i in (-2, -1, 0, 1, 2):
            off = i * step
            half = math.sqrt(max(0.0, radius * radius - off * off))
            if half > 2:
                c.line(cx - half, cy + off, cx + half, cy + off)
                c.line(cx + off, cy - half, cx + off, cy + half)
    elif k == 4:
        # Solid calm accent circle
        c.setFillColor(hex_alpha(color, alpha * 0.48))
        c.circle(cx, cy, radius * 0.88, stroke=0, fill=1)
    elif k == 5:
        # Open book / radiating arcs
        c.setLineWidth(0.7)
        for i in range(5):
            dy = (i - 2) * (radius * 0.28)
            p = c.beginPath()
            p.moveTo(cx - radius * 0.88, cy + dy + radius * 0.18)
            p.curveTo(cx - radius * 0.3, cy + dy + radius * 0.38, cx, cy + dy, cx, cy + dy - radius * 0.18)
            p.curveTo(cx, cy + dy, cx + radius * 0.3, cy + dy + radius * 0.38, cx + radius * 0.88, cy + dy + radius * 0.18)
            c.drawPath(p, stroke=1, fill=0)
    elif k == 6:
        # Geometric diamond rosette
        c.setLineWidth(0.8)
        for deg in range(0, 180, 30):
            rad = math.radians(deg)
            c.line(
                cx - math.cos(rad) * radius,
                cy - math.sin(rad) * radius,
                cx + math.cos(rad) * radius,
                cy + math.sin(rad) * radius,
            )
        c.circle(cx, cy, radius * 0.55, stroke=1, fill=0)
        c.circle(cx, cy, radius * 0.92, stroke=1, fill=0)
    else:
        # Chevron waves inside circle
        c.setLineWidth(0.85)
        for row in (-2, -1, 0, 1, 2):
            ry = cy + row * radius * 0.34
            w = math.sqrt(max(0.0, radius * radius - (row * radius * 0.34) ** 2)) * 0.85
            if w < 4:
                continue
            segs = 4
            dx = (2 * w) / segs
            p = c.beginPath()
            for s in range(segs + 1):
                px = cx - w + s * dx
                py = ry + (2.4 if s % 2 == 1 else -2.4)
                if s == 0:
                    p.moveTo(px, py)
                else:
                    p.lineTo(px, py)
            c.drawPath(p, stroke=1, fill=0)
    c.restoreState()


def draw_five_symbol_legend(c: Canvas, right_x: float, y_top: float) -> None:
    """Draws the iconic 5 feedback symbols legend: □ 중요한 일  / 진행중  X 완료  — 취소  → 연기·위임."""
    items = [
        ("box", "중요한 일"),
        ("slash", "진행중"),
        ("x", "완료"),
        ("dash", "취소"),
        ("arrow", "연기·위임"),
    ]
    # Draw from left starting at right_x - 165
    x = right_x - 164.0
    for kind, label in items:
        bx = x
        by = y_top - 6.0
        draw_rect_top(c, bx, by, 6.2, 6.2, fill="#FFFFFF", stroke="#4C525C", stroke_w=0.6)
        if kind == "slash":
            draw_line_top(c, bx + 1.0, by + 5.2, bx + 5.2, by + 1.0, color="#4C525C", width=0.7)
        elif kind == "x":
            draw_line_top(c, bx + 1.0, by + 1.0, bx + 5.2, by + 5.2, color="#4C525C", width=0.7)
            draw_line_top(c, bx + 5.2, by + 1.0, bx + 1.0, by + 5.2, color="#4C525C", width=0.7)
        elif kind == "dash":
            draw_line_top(c, bx + 1.0, by + 3.1, bx + 5.2, by + 3.1, color="#4C525C", width=0.8)
        elif kind == "arrow":
            draw_line_top(c, bx + 1.0, by + 3.1, bx + 5.0, by + 3.1, color="#4C525C", width=0.7)
            draw_line_top(c, bx + 3.4, by + 1.6, bx + 5.2, by + 3.1, color="#4C525C", width=0.7)
            draw_line_top(c, bx + 3.4, by + 4.6, bx + 5.2, by + 3.1, color="#4C525C", width=0.7)
        draw_text_top(c, bx + 8.5, y_top - 1.0, label, font=FONT_SANS, size=5.3, color="#555C66")
        x += 33.0 if kind != "arrow" else 36.0
