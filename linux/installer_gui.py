#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2026 MOSSLS
"""Material Design 3 Expressive graphical installer for MOS Suite v2.0.0 (Linux).

Follows the official m3.material.io specifications and the 11 personal desktop M3 rules:
- Pure tonal surface-container layering (zero 1px border sprawl, zero Dividers).
- Custom QPainter controls with real damped-spring motion (Spatial vs Effects).
- Sliding Nav Rail capsule + velocity-stretched leading primary dot.
- Analytic zero-overflow rounded-rect Material ripples + 0.97 press scale + corner morphing.
- Independent morphing choice pills (pill <-> 8px rounded square + rounded checkmark).
- Segmented rounded-corner list cards (18px outer / 8px inner / 3px gap).
- Low-petal morphing loader (4-petal <-> pentagon <-> capsule <-> 6-petal <-> ellipse).
- Strict M3 type scale (24/22/16/14/12/11, weights 400/500, zero CJK letter-spacing) & optical centering.
"""

from __future__ import annotations

import math
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from PyQt6 import QtCore, QtGui, QtWidgets

import mos_installer_core as core

# ---- M3 Dark Semantic Color Roles (zero bare hex inside widget logic) ----
T: Dict[str, str] = {
    "primary": "#D0BCFF",
    "on_primary": "#381E72",
    "primary_container": "#4F378B",
    "on_primary_container": "#EADDFF",
    "secondary": "#CCC2DC",
    "on_secondary": "#332D41",
    "secondary_container": "#4A4458",
    "on_secondary_container": "#E8DEF8",
    "tertiary": "#EFB8C8",
    "tertiary_container": "#633B48",
    "on_tertiary_container": "#FFD8E4",
    "error": "#F2B8B5",
    "on_error": "#601410",
    "error_container": "#8C1D18",
    "on_error_container": "#F9DEDC",
    "surface": "#141218",
    "surface_container_lowest": "#0F0D13",
    "surface_container_low": "#1D1B20",
    "surface_container": "#211F26",
    "surface_container_high": "#2B2930",
    "surface_container_highest": "#36343B",
    "on_surface": "#E6E0E9",
    "on_surface_variant": "#CAC4D0",
    "outline": "#938F99",
    "outline_variant": "#49454F",
}

FONT_STACK = ["Noto Sans SC", "Noto Sans CJK SC", "Microsoft YaHei UI", "Roboto", "Sans Serif"]

# ---- Damped Spring Physics (matches personal-rust-spec §2) ----
# (damping_ratio, stiffness)
SPRING_BOUNCE_DOT = (0.52, 660.0)       # Navigation Rail / View switch
SPRING_FAST_SPATIAL = (0.60, 800.0)     # Press scale, corner morph, independent toggle
SPRING_FAST_EFFECTS = (1.00, 3800.0)    # State layer alpha, color crossfade (no overshoot)
SPRING_LOADER_MORPH = (0.60, 200.0)     # Low-petal morph step


class SpringValue:
    def __init__(self, initial: float, spec: Tuple[float, float]):
        self.value = float(initial)
        self.target = float(initial)
        self.vel = 0.0
        self.damping, self.stiffness = spec

    def snap(self, v: float) -> None:
        self.value = float(v)
        self.target = float(v)
        self.vel = 0.0

    def step(self, dt: float) -> bool:
        dt = max(0.001, min(dt, 0.032))
        # Semi-implicit Euler sub-stepped for unconditional stability
        sub = 2
        h = dt / sub
        omega = math.sqrt(self.stiffness)
        c = 2.0 * self.damping * omega
        for _ in range(sub):
            acc = self.stiffness * (self.target - self.value) - c * self.vel
            self.vel += acc * h
            self.value += self.vel * h
        settled = abs(self.target - self.value) < 0.0015 and abs(self.vel) < 0.008
        if settled:
            self.value = self.target
            self.vel = 0.0
            return False
        return True


class MotionHub(QtCore.QObject):
    """Single shared 60fps animation tick hub for all custom M3 widgets."""

    def __init__(self):
        super().__init__()
        self._callbacks: List[Callable[[float], bool]] = []
        self._timer = QtCore.QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        self._last = time.monotonic()

    def subscribe(self, cb: Callable[[float], bool]) -> None:
        if cb not in self._callbacks:
            self._callbacks.append(cb)
        if not self._timer.isActive():
            self._last = time.monotonic()
            self._timer.start()

    def unsubscribe(self, cb: Callable[[float], bool]) -> None:
        if cb in self._callbacks:
            self._callbacks.remove(cb)
        if not self._callbacks and self._timer.isActive():
            self._timer.stop()

    def _tick(self) -> None:
        now = time.monotonic()
        dt = max(0.001, min(now - self._last, 0.05))
        self._last = now
        keep: List[Callable[[float], bool]] = []
        for cb in list(self._callbacks):
            try:
                alive = bool(cb(dt))
            except RuntimeError:
                # Wrapped C++ Qt object was destroyed during page rebuild
                continue
            except Exception:
                continue
            if alive:
                keep.append(cb)
        self._callbacks = keep
        if not self._callbacks:
            self._timer.stop()


MOTION = MotionHub()


def qcol(role: str, alpha: float = 1.0) -> QtGui.QColor:
    c = QtGui.QColor(T[role])
    c.setAlphaF(max(0.0, min(1.0, alpha)))
    return c


def lerp_color(a: QtGui.QColor, b: QtGui.QColor, t: float) -> QtGui.QColor:
    t = max(0.0, min(1.0, t))
    return QtGui.QColor.fromRgbF(
        a.redF() + (b.redF() - a.redF()) * t,
        a.greenF() + (b.greenF() - a.greenF()) * t,
        a.blueF() + (b.blueF() - a.blueF()) * t,
        a.alphaF() + (b.alphaF() - a.alphaF()) * t,
    )


def make_font(px: int, medium: bool = False) -> QtGui.QFont:
    f = QtGui.QFont()
    f.setFamilies(FONT_STACK)
    f.setPixelSize(px)
    # M3 baseline weights: 400 regular, 500 medium (never screaming 700 on ordinary UI)
    f.setWeight(QtGui.QFont.Weight.Medium if medium else QtGui.QFont.Weight.Normal)
    f.setLetterSpacing(QtGui.QFont.SpacingType.AbsoluteSpacing, 0.0)
    return f


def rounded_rect_path(rect: QtCore.QRectF, tl: float, tr: float, br: float, bl: float) -> QtGui.QPainterPath:
    """Exact rounded rectangle path with independent per-corner radii."""
    w = max(0.0, rect.width())
    h = max(0.0, rect.height())
    max_r = min(w, h) * 0.5
    tl = max(0.0, min(tl, max_r))
    tr = max(0.0, min(tr, max_r))
    br = max(0.0, min(br, max_r))
    bl = max(0.0, min(bl, max_r))
    x0, y0 = rect.left(), rect.top()
    x1, y1 = rect.right(), rect.bottom()
    p = QtGui.QPainterPath()
    p.moveTo(x0 + tl, y0)
    p.lineTo(x1 - tr, y0)
    if tr > 0:
        p.arcTo(QtCore.QRectF(x1 - 2 * tr, y0, 2 * tr, 2 * tr), 90, -90)
    p.lineTo(x1, y1 - br)
    if br > 0:
        p.arcTo(QtCore.QRectF(x1 - 2 * br, y1 - 2 * br, 2 * br, 2 * br), 0, -90)
    p.lineTo(x0 + bl, y1)
    if bl > 0:
        p.arcTo(QtCore.QRectF(x0, y1 - 2 * bl, 2 * bl, 2 * bl), -90, -90)
    p.lineTo(x0, y0 + tl)
    if tl > 0:
        p.arcTo(QtCore.QRectF(x0, y0, 2 * tl, 2 * tl), 180, -90)
    p.closeSubpath()
    return p


def pill_path(rect: QtCore.QRectF, r: float) -> QtGui.QPainterPath:
    return rounded_rect_path(rect, r, r, r, r)


def draw_rounded_check(painter: QtGui.QPainter, rect: QtCore.QRectF, color: QtGui.QColor, stroke_w: float = 2.0, progress: float = 1.0) -> None:
    """Material Symbols Rounded checkmark with round caps and round elbow join."""
    if progress <= 0.01:
        return
    p0 = QtCore.QPointF(rect.left() + rect.width() * 0.20, rect.top() + rect.height() * 0.54)
    p1 = QtCore.QPointF(rect.left() + rect.width() * 0.42, rect.top() + rect.height() * 0.76)
    p2 = QtCore.QPointF(rect.left() + rect.width() * 0.82, rect.top() + rect.height() * 0.28)
    path = QtGui.QPainterPath(p0)
    if progress < 0.4:
        t = progress / 0.4
        path.lineTo(p0.x() + (p1.x() - p0.x()) * t, p0.y() + (p1.y() - p0.y()) * t)
    else:
        path.lineTo(p1)
        t = min(1.0, (progress - 0.4) / 0.6)
        path.lineTo(p1.x() + (p2.x() - p1.x()) * t, p1.y() + (p2.y() - p1.y()) * t)
    pen = QtGui.QPen(color, stroke_w, QtCore.Qt.PenStyle.SolidLine, QtCore.Qt.PenCapStyle.RoundCap, QtCore.Qt.PenJoinStyle.RoundJoin)
    painter.save()
    painter.setPen(pen)
    painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
    painter.drawPath(path)
    painter.restore()


def optical_center_text(
    painter: QtGui.QPainter,
    rect: QtCore.QRectF,
    text: str,
    font: QtGui.QFont,
    color: QtGui.QColor,
    align_left: bool = False,
) -> None:
    """Optical CJK/Latin centering (compensates CJK descender/internal leading)."""
    painter.save()
    painter.setFont(font)
    painter.setPen(color)
    fm = QtGui.QFontMetricsF(font)
    # Use cap/ink center instead of full line-height box so CJK doesn't sink low.
    ink_shift = (fm.descent() - fm.leading()) * 0.18
    r = QtCore.QRectF(rect.left(), rect.top() - ink_shift, rect.width(), rect.height())
    flags = (
        QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter
        if align_left
        else QtCore.Qt.AlignmentFlag.AlignCenter
    )
    painter.drawText(r, flags, text)
    painter.restore()


class RippleList:
    """Analytic zero-overflow Material ripples clipped to exact rounded widget path."""

    def __init__(self):
        self.items: List[Tuple[QtCore.QPointF, float, float, float]] = []  # (origin, progress, alpha, max_r)

    def spawn(self, pos: QtCore.QPointF, rect: QtCore.QRectF) -> None:
        max_r = 0.0
        for cx in (rect.left(), rect.right()):
            for cy in (rect.top(), rect.bottom()):
                max_r = max(max_r, math.hypot(pos.x() - cx, pos.y() - cy))
        self.items.append((pos, 0.0, 0.16, max(16.0, max_r * 1.05)))

    def step(self, dt: float) -> bool:
        nxt = []
        for pos, prog, alpha, max_r in self.items:
            prog = min(1.0, prog + dt * 3.1)
            alpha = max(0.0, alpha - dt * (0.28 if prog > 0.4 else 0.12))
            if alpha > 0.004:
                nxt.append((pos, prog, alpha, max_r))
        self.items = nxt
        return bool(self.items)

    def paint(self, painter: QtGui.QPainter, clip_path: QtGui.QPainterPath, fg_role: str) -> None:
        if not self.items:
            return
        painter.save()
        painter.setClipPath(clip_path)
        for pos, prog, alpha, max_r in self.items:
            # Emphasized ease-out expansion
            eased = 1.0 - (1.0 - prog) ** 3
            r = max_r * eased
            grad = QtGui.QRadialGradient(pos, max(1.0, r))
            c_in = qcol(fg_role, alpha)
            c_mid = qcol(fg_role, alpha * 0.85)
            c_out = qcol(fg_role, 0.0)
            grad.setColorAt(0.0, c_in)
            grad.setColorAt(0.82, c_mid)
            grad.setColorAt(1.0, c_out)
            painter.setPen(QtCore.Qt.PenStyle.NoPen)
            painter.setBrush(grad)
            painter.drawEllipse(pos, r, r)
        painter.restore()


# ---- Custom M3 Widgets (zero QSS border-radius pitfalls) ----


class M3Button(QtWidgets.QAbstractButton):
    """Official M3 40dp Pill Button with spring press scale (0.97), corner morph, state layers & ripple."""

    def __init__(self, text: str = "", style: str = "filled", height: int = 40, parent: Optional[QtWidgets.QWidget] = None):
        super().__init__(parent)
        self.btn_style = style  # filled | tonal | outlined | text | danger
        self._btn_h = height
        self._hovered = False
        self._pressed = False
        self._state_alpha = SpringValue(0.0, SPRING_FAST_EFFECTS)
        self._press_t = SpringValue(0.0, SPRING_FAST_SPATIAL)
        self._ripples = RippleList()
        self.setText(text)
        self.setFont(make_font(14, medium=True))
        self.setFixedHeight(height)
        self.setCursor(QtGui.QCursor(QtCore.Qt.CursorShape.PointingHandCursor))
        self.setFocusPolicy(QtCore.Qt.FocusPolicy.TabFocus)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_Hover, True)
        self.setSizePolicy(QtWidgets.QSizePolicy.Policy.Preferred, QtWidgets.QSizePolicy.Policy.Fixed)

    def setText(self, text: str) -> None:  # noqa: N802
        super().setText(text)
        self.updateGeometry()
        self.update()

    def set_style_role(self, style: str) -> None:
        self.btn_style = style
        self.update()

    def sizeHint(self) -> QtCore.QSize:
        fm = QtGui.QFontMetricsF(self.font())
        pad_x = 14 if self.btn_style == "text" else 24
        min_w = 64 if self.btn_style == "text" else 96
        w = max(min_w, int(math.ceil(fm.horizontalAdvance(self.text()) + pad_x * 2)))
        return QtCore.QSize(w, self._btn_h)

    def minimumSizeHint(self) -> QtCore.QSize:
        return self.sizeHint()

    def _wake(self) -> None:
        MOTION.subscribe(self._on_tick)

    def _on_tick(self, dt: float) -> bool:
        a = self._state_alpha.step(dt)
        b = self._press_t.step(dt)
        c = self._ripples.step(dt)
        self.update()
        return a or b or c

    def _update_targets(self) -> None:
        if not self.isEnabled():
            self._state_alpha.target = 0.0
            self._press_t.target = 0.0
        elif self._pressed:
            self._state_alpha.target = 0.10
            self._press_t.target = 1.0
        elif self._hovered:
            self._state_alpha.target = 0.08
            self._press_t.target = 0.0
        elif self.hasFocus():
            self._state_alpha.target = 0.10
            self._press_t.target = 0.0
        else:
            self._state_alpha.target = 0.0
            self._press_t.target = 0.0
        self._wake()

    def enterEvent(self, event):
        self._hovered = True
        self._update_targets()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self._update_targets()
        super().leaveEvent(event)

    def focusInEvent(self, event):
        self._update_targets()
        super().focusInEvent(event)

    def focusOutEvent(self, event):
        self._update_targets()
        super().focusOutEvent(event)

    def mousePressEvent(self, event: QtGui.QMouseEvent):
        if self.isEnabled() and event.button() == QtCore.Qt.MouseButton.LeftButton:
            self._pressed = True
            self._ripples.spawn(event.position(), QtCore.QRectF(self.rect()))
            self._update_targets()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event: QtGui.QMouseEvent):
        self._pressed = False
        self._update_targets()
        super().mouseReleaseEvent(event)

    def paintEvent(self, _event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QtGui.QPainter.RenderHint.TextAntialiasing, True)

        # Press scale (0.97) around center without affecting layout
        pt = self._press_t.value
        scale = 1.0 - 0.03 * pt
        w, h = float(self.width()), float(self.height())
        sw, sh = w * scale, h * scale
        rect = QtCore.QRectF((w - sw) * 0.5, (h - sh) * 0.5, sw, sh)
        if self.btn_style == "outlined":
            rect = rect.adjusted(0.75, 0.75, -0.75, -0.75)

        base_r = sh * 0.5
        morph_r = max(12.0, base_r - (base_r - 12.0) * max(0.0, pt))
        path = pill_path(rect, morph_r)

        if not self.isEnabled():
            bg = qcol("on_surface", 0.12) if self.btn_style in ("filled", "tonal", "danger") else QtGui.QColor(0, 0, 0, 0)
            fg_role = "on_surface"
            fg = qcol("on_surface", 0.38)
            border_c = qcol("on_surface", 0.12) if self.btn_style == "outlined" else None
        elif self.btn_style == "filled":
            bg, fg_role, fg, border_c = qcol("primary"), "on_primary", qcol("on_primary"), None
        elif self.btn_style == "tonal":
            bg, fg_role, fg, border_c = qcol("secondary_container"), "on_secondary_container", qcol("on_secondary_container"), None
        elif self.btn_style == "danger":
            bg, fg_role, fg, border_c = qcol("error_container"), "on_error_container", qcol("on_error_container"), None
        elif self.btn_style == "outlined":
            bg, fg_role, fg, border_c = QtGui.QColor(0, 0, 0, 0), "primary", qcol("primary"), qcol("outline")
        else:
            bg, fg_role, fg, border_c = QtGui.QColor(0, 0, 0, 0), "primary", qcol("primary"), None

        if bg.alpha() > 0:
            p.fillPath(path, bg)
        if self._state_alpha.value > 0.002 and self.isEnabled():
            p.fillPath(path, qcol(fg_role, self._state_alpha.value))
        self._ripples.paint(p, path, fg_role)

        if border_c is not None:
            pen = QtGui.QPen(border_c, 1.0)
            p.setPen(pen)
            p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
            p.drawPath(path)

        # Legal keyboard focus ring (2px)
        if self.hasFocus() and self.focusPolicy() != QtCore.Qt.FocusPolicy.NoFocus:
            fr = rect.adjusted(1.5, 1.5, -1.5, -1.5)
            p.setPen(QtGui.QPen(qcol("primary"), 2.0))
            p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
            p.drawPath(pill_path(fr, max(10.0, morph_r - 1.0)))

        optical_center_text(p, rect, self.text(), self.font(), fg)


class M3ChoicePill(QtWidgets.QAbstractButton):
    """Independent morphing choice control (Rule #3): pill (18px) <-> rounded square (8px) + rounded checkmark + ripple."""

    def __init__(self, text: str, height: int = 36, compact: bool = False, parent: Optional[QtWidgets.QWidget] = None):
        super().__init__(parent)
        self._h = height
        self._compact = compact
        self._selected = False
        self._hovered = False
        self._pressed = False
        self._sel_t = SpringValue(0.0, SPRING_FAST_SPATIAL)
        self._press_t = SpringValue(0.0, SPRING_FAST_SPATIAL)
        self._state_alpha = SpringValue(0.0, SPRING_FAST_EFFECTS)
        self._ripples = RippleList()
        self.setText(text)
        self.setFont(make_font(12 if compact else 14, medium=True))
        self.setFixedHeight(height)
        self.setCursor(QtGui.QCursor(QtCore.Qt.CursorShape.PointingHandCursor))
        self.setFocusPolicy(QtCore.Qt.FocusPolicy.TabFocus)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_Hover, True)

    def set_selected(self, val: bool, snap: bool = False) -> None:
        self._selected = bool(val)
        if snap:
            self._sel_t.snap(1.0 if self._selected else 0.0)
            self.update()
        else:
            self._sel_t.target = 1.0 if self._selected else 0.0
            MOTION.subscribe(self._on_tick)

    def sizeHint(self) -> QtCore.QSize:
        fm = QtGui.QFontMetricsF(self.font())
        pad = 14 if self._compact else 18
        extra = 18 if self._selected else 0
        return QtCore.QSize(int(math.ceil(fm.horizontalAdvance(self.text()) + pad * 2 + extra)), self._h)

    def _on_tick(self, dt: float) -> bool:
        a = self._sel_t.step(dt)
        b = self._press_t.step(dt)
        c = self._state_alpha.step(dt)
        d = self._ripples.step(dt)
        self.update()
        return a or b or c or d

    def _sync_state(self) -> None:
        if not self.isEnabled():
            self._state_alpha.target = 0.0
            self._press_t.target = 0.0
        elif self._pressed:
            self._state_alpha.target = 0.10
            self._press_t.target = 1.0
        elif self._hovered:
            self._state_alpha.target = 0.08
            self._press_t.target = 0.0
        else:
            self._state_alpha.target = 0.0
            self._press_t.target = 0.0
        MOTION.subscribe(self._on_tick)

    def enterEvent(self, e):
        self._hovered = True
        self._sync_state()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hovered = False
        self._sync_state()
        super().leaveEvent(e)

    def mousePressEvent(self, e: QtGui.QMouseEvent):
        if self.isEnabled() and e.button() == QtCore.Qt.MouseButton.LeftButton:
            self._pressed = True
            self._ripples.spawn(e.position(), QtCore.QRectF(self.rect()))
            self._sync_state()
        super().mousePressEvent(e)

    def mouseReleaseEvent(self, e: QtGui.QMouseEvent):
        self._pressed = False
        self._sync_state()
        super().mouseReleaseEvent(e)

    def paintEvent(self, _e):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QtGui.QPainter.RenderHint.TextAntialiasing, True)

        st = max(0.0, min(1.0, self._sel_t.value))
        pt = self._press_t.value
        scale = 1.0 - 0.03 * pt
        w, h = float(self.width()), float(self.height())
        sw, sh = w * scale, h * scale
        rect = QtCore.QRectF((w - sw) * 0.5, (h - sh) * 0.5, sw, sh)

        # Unselected: full pill <-> Selected: 8px rounded square (Rule #3), raised to 16px on press (Rule #11)
        r_rest = sh * 0.5 + (8.0 - sh * 0.5) * st
        r = r_rest + (14.0 - r_rest) * max(0.0, pt)
        path = pill_path(rect, r)

        bg = lerp_color(qcol("surface_container_high"), qcol("secondary_container"), st)
        fg_role = "on_secondary_container" if st > 0.5 else "on_surface_variant"
        fg = lerp_color(qcol("on_surface_variant"), qcol("on_secondary_container"), st)
        if not self.isEnabled():
            bg = qcol("on_surface", 0.12)
            fg = qcol("on_surface", 0.38)

        p.fillPath(path, bg)
        if self._state_alpha.value > 0.002 and self.isEnabled():
            p.fillPath(path, qcol(fg_role, self._state_alpha.value))
        self._ripples.paint(p, path, fg_role)

        # Optical inline checkmark + text group
        fm = QtGui.QFontMetricsF(self.font())
        tw = fm.horizontalAdvance(self.text())
        chk_w = (14.0 if self._compact else 16.0) * st
        gap = 6.0 * st
        total_w = chk_w + gap + tw
        sx = rect.center().x() - total_w * 0.5
        if st > 0.05:
            cr = QtCore.QRectF(sx, rect.center().y() - chk_w * 0.5, chk_w, chk_w)
            draw_rounded_check(p, cr, fg, stroke_w=1.9, progress=min(1.0, st * 1.15))
        tr_rect = QtCore.QRectF(sx + chk_w + gap, rect.top(), tw + 2.0, rect.height())
        optical_center_text(p, tr_rect, self.text(), self.font(), fg, align_left=True)


class M3NavRail(QtWidgets.QWidget):
    """Expanded Navigation Rail (Rule #6): sliding capsule + velocity-stretched primary leading dot."""

    step_clicked = QtCore.pyqtSignal(int)

    def __init__(self, parent: Optional[QtWidgets.QWidget] = None):
        super().__init__(parent)
        self.labels: List[str] = ["", "", "", "", ""]
        self.active = 0
        self.locked = False
        self._hovered_idx = -1
        self._item_h = 48.0
        self._gap = 6.0
        self._top_y = 92.0
        self._pad_x = 12.0
        self._capsule_y = SpringValue(0.0, SPRING_BOUNCE_DOT)
        self._dot_y = SpringValue(0.0, SPRING_BOUNCE_DOT)
        self.setMouseTracking(True)
        self.setFixedWidth(228)

    def item_rect(self, idx: int) -> QtCore.QRectF:
        y = self._top_y + idx * (self._item_h + self._gap)
        return QtCore.QRectF(self._pad_x, y, self.width() - self._pad_x * 2, self._item_h)

    def set_active(self, idx: int, snap: bool = False) -> None:
        self.active = max(0, min(len(self.labels) - 1, idx))
        target_y = self._top_y + self.active * (self._item_h + self._gap)
        if snap:
            self._capsule_y.snap(target_y)
            self._dot_y.snap(target_y + self._item_h * 0.5)
            self.update()
        else:
            self._capsule_y.target = target_y
            self._dot_y.target = target_y + self._item_h * 0.5
            MOTION.subscribe(self._on_tick)

    def _on_tick(self, dt: float) -> bool:
        a = self._capsule_y.step(dt)
        b = self._dot_y.step(dt)
        self.update()
        return a or b

    def mouseMoveEvent(self, e: QtGui.QMouseEvent):
        hit = -1
        for i in range(len(self.labels)):
            if self.item_rect(i).contains(e.position()) and not self.locked and i < 4:
                hit = i
                break
        if hit != self._hovered_idx:
            self._hovered_idx = hit
            self.setCursor(QtGui.QCursor(QtCore.Qt.CursorShape.PointingHandCursor if hit >= 0 else QtCore.Qt.CursorShape.ArrowCursor))
            self.update()

    def leaveEvent(self, e):
        if self._hovered_idx != -1:
            self._hovered_idx = -1
            self.update()

    def mousePressEvent(self, e: QtGui.QMouseEvent):
        if self.locked or e.button() != QtCore.Qt.MouseButton.LeftButton:
            return
        for i in range(4):
            if self.item_rect(i).contains(e.position()):
                self.step_clicked.emit(i)
                return

    def paintEvent(self, _e):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QtGui.QPainter.RenderHint.TextAntialiasing, True)

        # Layer 0: pure surface_container_low fill (no right divider line!)
        p.fillRect(self.rect(), qcol("surface_container_low"))

        # Layer 1: hover pill (no ripple on nav rail per Rule #3)
        if self._hovered_idx >= 0 and self._hovered_idx != self.active:
            hr = self.item_rect(self._hovered_idx)
            p.fillPath(pill_path(hr, self._item_h * 0.5), qcol("on_surface", 0.08))

        # Layer 2: sliding secondary/primary container capsule
        cr = QtCore.QRectF(self._pad_x, self._capsule_y.value, self.width() - self._pad_x * 2, self._item_h)
        p.fillPath(pill_path(cr, self._item_h * 0.5), qcol("primary_container"))

        # Layer 3: labels (baseline 14px medium, never 700)
        f_lbl = make_font(14, medium=True)
        for i, txt in enumerate(self.labels):
            r = self.item_rect(i)
            tr_r = QtCore.QRectF(r.left() + 26.0, r.top(), r.width() - 36.0, r.height())
            if i == self.active:
                col = qcol("on_primary_container")
            elif i == 4 or self.locked:
                col = qcol("on_surface_variant", 0.55)
            else:
                col = qcol("on_surface_variant")
            optical_center_text(p, tr_r, txt, f_lbl, col, align_left=True)

        # Layer 4: top-layer primary leading dot stretched vertically by velocity
        speed = abs(self._dot_y.vel)
        stretch = min(22.0, speed * 0.022)
        dot_w = 5.0
        dot_h = 8.0 + stretch
        dot_rect = QtCore.QRectF(self._pad_x + 11.0, self._dot_y.value - dot_h * 0.5, dot_w, dot_h)
        p.fillPath(pill_path(dot_rect, dot_w * 0.5), qcol("primary"))


class M3EffectCard(QtWidgets.QWidget):
    """Tonal filled effect selection card (zero border), press scale 0.97, rounded checkmark & ripple."""

    toggled = QtCore.pyqtSignal(str, bool)

    def __init__(self, eff: dict, group_label: str, installed: bool, lang: str, names_res: str):
        super().__init__()
        self.eff_id = eff["id"]
        self.title = eff["nameEn"] if names_res == "en" else eff["nameZh"]
        meta_parts = [group_label, f"v{eff['version']}"]
        if eff.get("customUi"):
            meta_parts.append("交互 UI" if lang == "zh" else "Custom UI")
        if eff.get("aiDepth"):
            meta_parts.append("AI 深度" if lang == "zh" else "AI Depth")
        self.meta = " · ".join(meta_parts)
        self.is_helper = eff["type"] == "helper"
        self.badge_txt = ("助手" if lang == "zh" else "Helper") if self.is_helper else "WASM"
        self.installed_txt = ("已装" if lang == "zh" else "Installed") if installed else ""

        self.selected = True
        self._hovered = False
        self._pressed = False
        self._sel_t = SpringValue(1.0, SPRING_FAST_SPATIAL)
        self._press_t = SpringValue(0.0, SPRING_FAST_SPATIAL)
        self._state_alpha = SpringValue(0.0, SPRING_FAST_EFFECTS)
        self._ripples = RippleList()
        self.setFixedHeight(64)
        self.setCursor(QtGui.QCursor(QtCore.Qt.CursorShape.PointingHandCursor))
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_Hover, True)

    def set_selected(self, val: bool, emit: bool = False, snap: bool = False) -> None:
        self.selected = bool(val)
        if snap:
            self._sel_t.snap(1.0 if self.selected else 0.0)
            self.update()
        else:
            self._sel_t.target = 1.0 if self.selected else 0.0
            MOTION.subscribe(self._on_tick)
        if emit:
            self.toggled.emit(self.eff_id, self.selected)

    def _on_tick(self, dt: float) -> bool:
        a = self._sel_t.step(dt)
        b = self._press_t.step(dt)
        c = self._state_alpha.step(dt)
        d = self._ripples.step(dt)
        self.update()
        return a or b or c or d

    def _sync(self) -> None:
        if self._pressed:
            self._state_alpha.target = 0.10
            self._press_t.target = 1.0
        elif self._hovered:
            self._state_alpha.target = 0.08
            self._press_t.target = 0.0
        else:
            self._state_alpha.target = 0.0
            self._press_t.target = 0.0
        MOTION.subscribe(self._on_tick)

    def enterEvent(self, e):
        self._hovered = True
        self._sync()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hovered = False
        self._sync()
        super().leaveEvent(e)

    def mousePressEvent(self, e: QtGui.QMouseEvent):
        if e.button() == QtCore.Qt.MouseButton.LeftButton:
            self._pressed = True
            self._ripples.spawn(e.position(), QtCore.QRectF(self.rect()))
            self._sync()

    def mouseReleaseEvent(self, e: QtGui.QMouseEvent):
        if self._pressed and e.button() == QtCore.Qt.MouseButton.LeftButton:
            self._pressed = False
            if self.rect().contains(e.position().toPoint()):
                self.set_selected(not self.selected, emit=True)
            self._sync()

    def paintEvent(self, _e):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QtGui.QPainter.RenderHint.TextAntialiasing, True)

        st = max(0.0, min(1.0, self._sel_t.value))
        pt = self._press_t.value
        scale = 1.0 - 0.03 * pt
        w, h = float(self.width()), float(self.height())
        sw, sh = w * scale, h * scale
        rect = QtCore.QRectF((w - sw) * 0.5, (h - sh) * 0.5, sw, sh)
        rad = 12.0 + 4.0 * max(0.0, pt)
        path = pill_path(rect, rad)

        # Tonal container shift — zero 1px borders!
        bg = lerp_color(qcol("surface_container"), lerp_color(qcol("surface_container"), qcol("primary_container"), 0.58), st)
        p.fillPath(path, bg)
        if self._state_alpha.value > 0.002:
            p.fillPath(path, qcol("on_primary_container" if st > 0.5 else "on_surface", self._state_alpha.value))
        self._ripples.paint(p, path, "on_primary_container" if st > 0.5 else "on_surface")

        # Morphing checkbox badge (rounded 4px check <-> soft circle outline)
        chk_r = QtCore.QRectF(rect.left() + 14.0, rect.center().y() - 10.0, 20.0, 20.0)
        chk_path = pill_path(chk_r, 10.0 - 4.0 * st)
        if st > 0.05:
            p.fillPath(chk_path, lerp_color(qcol("surface_container_highest"), qcol("primary"), st))
            draw_rounded_check(p, chk_r, qcol("on_primary", st), stroke_w=2.1, progress=st)
        else:
            p.fillPath(chk_path, qcol("surface_container_highest"))

        # Badge (M3 Chip 8px radius, tonal)
        f_badge = make_font(11, medium=True)
        fm_b = QtGui.QFontMetricsF(f_badge)
        bw = fm_b.horizontalAdvance(self.badge_txt) + 14.0
        bx = rect.right() - 12.0 - bw
        by = rect.center().y() - (11.0 if not self.installed_txt else 16.0)
        br = QtCore.QRectF(bx, by, bw, 20.0)
        b_bg = qcol("primary_container") if self.is_helper else qcol("surface_container_highest")
        b_fg = qcol("on_primary_container") if self.is_helper else qcol("secondary")
        p.fillPath(pill_path(br, 8.0), b_bg)
        optical_center_text(p, br, self.badge_txt, f_badge, b_fg)

        if self.installed_txt:
            ir = QtCore.QRectF(bx - 10.0, by + 21.0, bw + 10.0, 14.0)
            optical_center_text(p, ir, self.installed_txt, make_font(11, medium=True), qcol("primary"))

        # Text column
        tx = chk_r.right() + 12.0
        tw = max(40.0, bx - tx - 8.0)
        optical_center_text(p, QtCore.QRectF(tx, rect.top() + 11.0, tw, 22.0), self.title, make_font(14, medium=True), qcol("on_surface"), align_left=True)
        optical_center_text(p, QtCore.QRectF(tx, rect.top() + 34.0, tw, 18.0), self.meta, make_font(12, medium=False), qcol("on_surface_variant"), align_left=True)


class M3CheckTile(QtWidgets.QAbstractButton):
    """Tonal checkbox row with crisp QPainter rounded-cap checkmark & wrapping body."""

    def __init__(self, text: str, parent: Optional[QtWidgets.QWidget] = None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(True)
        self.setText(text)
        self.setFont(make_font(14, medium=False))
        self._hovered = False
        self._pressed = False
        self._chk_t = SpringValue(1.0, SPRING_FAST_SPATIAL)
        self._state_alpha = SpringValue(0.0, SPRING_FAST_EFFECTS)
        self._ripples = RippleList()
        self.setFixedHeight(34)
        self.setCursor(QtGui.QCursor(QtCore.Qt.CursorShape.PointingHandCursor))
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_Hover, True)
        self.toggled.connect(self._on_toggled)

    def setChecked(self, checked: bool):
        super().setChecked(checked)
        if hasattr(self, "_chk_t"):
            self._chk_t.snap(1.0 if checked else 0.0)
            self.update()

    def _on_toggled(self, val: bool):
        self._chk_t.target = 1.0 if val else 0.0
        MOTION.subscribe(self._on_tick)

    def _on_tick(self, dt: float) -> bool:
        a = self._chk_t.step(dt)
        b = self._state_alpha.step(dt)
        c = self._ripples.step(dt)
        self.update()
        return a or b or c

    def _sync(self):
        if not self.isEnabled():
            self._state_alpha.target = 0.0
        elif self._pressed:
            self._state_alpha.target = 0.10
        elif self._hovered:
            self._state_alpha.target = 0.08
        else:
            self._state_alpha.target = 0.0
        MOTION.subscribe(self._on_tick)

    def enterEvent(self, e):
        self._hovered = True
        self._sync()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hovered = False
        self._sync()
        super().leaveEvent(e)

    def mousePressEvent(self, e: QtGui.QMouseEvent):
        if self.isEnabled() and e.button() == QtCore.Qt.MouseButton.LeftButton:
            self._pressed = True
            self._ripples.spawn(e.position(), QtCore.QRectF(self.rect()))
            self._sync()
        super().mousePressEvent(e)

    def mouseReleaseEvent(self, e: QtGui.QMouseEvent):
        self._pressed = False
        self._sync()
        super().mouseReleaseEvent(e)

    def paintEvent(self, _e):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QtGui.QPainter.RenderHint.TextAntialiasing, True)

        rect = QtCore.QRectF(self.rect())
        path = pill_path(rect, 10.0)
        if self._state_alpha.value > 0.002 and self.isEnabled():
            p.fillPath(path, qcol("on_surface", self._state_alpha.value))
        self._ripples.paint(p, path, "on_surface")

        # Always agree with logical checked state even if spring hasn't settled yet
        st = max(0.0, min(1.0, self._chk_t.value))
        if not self.isChecked() and st > 0.99:
            st = 0.0
        box = QtCore.QRectF(rect.left() + 6.0, rect.center().y() - 9.0, 18.0, 18.0)
        bp = pill_path(box, 5.0)
        if not self.isEnabled():
            p.fillPath(bp, qcol("on_surface", 0.12))
            if self.isChecked() and st > 0.1:
                draw_rounded_check(p, box, qcol("on_surface", 0.38), stroke_w=2.0, progress=st)
            fg = qcol("on_surface", 0.38)
        else:
            fill = lerp_color(qcol("surface_container_highest"), qcol("primary"), st)
            p.fillPath(bp, fill)
            if st > 0.05:
                draw_rounded_check(p, box, qcol("on_primary", st), stroke_w=2.2, progress=st)
            fg = qcol("on_surface")

        tr_r = QtCore.QRectF(box.right() + 12.0, rect.top(), rect.width() - box.right() - 18.0, rect.height())
        optical_center_text(p, tr_r, self.text(), self.font(), fg, align_left=True)


class M3PetalLoader(QtWidgets.QWidget):
    """Smooth M3 Expressive morphing petal loader: 4-leaf clover <-> rounded pentagon <-> smooth pill <-> 6-petal cookie <-> ellipse."""

    def __init__(self, size: int = 44, parent: Optional[QtWidgets.QWidget] = None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self._angle = 0.0
        self._morph_t = 0.0
        self._step_idx = 0
        self._active = True
        self.destroyed.connect(self.stop)
        MOTION.subscribe(self._on_tick)

    def stop(self):
        self._active = False
        try:
            MOTION.unsubscribe(self._on_tick)
        except Exception:
            pass

    def hideEvent(self, e):
        self.stop()
        super().hideEvent(e)

    def showEvent(self, e):
        if not self._active:
            self._active = True
            MOTION.subscribe(self._on_tick)
        super().showEvent(e)

    def _on_tick(self, dt: float) -> bool:
        if not self._active:
            return False
        self._angle += dt * 1.15
        self._morph_t += dt * 1.25
        if self._morph_t >= 1.0:
            self._morph_t -= 1.0
            self._step_idx = (self._step_idx + 1) % 5
        self.update()
        return True

    @staticmethod
    def _shape_radius(idx: int, theta: float) -> float:
        if idx == 0:    # 4-petal soft clover
            return 0.78 + 0.22 * math.cos(4.0 * theta)
        if idx == 1:    # rounded pentagon cookie
            return 0.86 + 0.14 * math.cos(5.0 * theta)
        if idx == 2:    # smooth rounded stadium/pill (no sharp abs() cusp)
            c = math.cos(theta)
            s = math.sin(theta)
            denom = math.pow(abs(c) ** 2.6 / (1.0 ** 2.6) + abs(s) ** 2.6 / (0.64 ** 2.6), 1.0 / 2.6)
            return 0.98 / max(denom, 1e-4)
        if idx == 3:    # 6-petal soft flower
            return 0.85 + 0.15 * math.cos(6.0 * theta)
        # smooth ellipse
        return 0.80 + 0.20 * math.cos(2.0 * theta)

    def paintEvent(self, _e):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
        cx, cy = self.width() * 0.5, self.height() * 0.5
        base_r = min(self.width(), self.height()) * 0.43
        a = self._step_idx
        b = (self._step_idx + 1) % 5
        # Smooth quintic ease-in-out for organic M3 morph feel
        t = max(0.0, min(1.0, self._morph_t))
        e = t * t * t * (t * (t * 6.0 - 15.0) + 10.0)
        steps = 128
        pts = []
        for i in range(steps):
            ang = (2.0 * math.pi * i) / steps
            ra = self._shape_radius(a, ang)
            rb = self._shape_radius(b, ang)
            rr = base_r * (ra + (rb - ra) * e)
            px = cx + rr * math.cos(ang + self._angle)
            py = cy + rr * math.sin(ang + self._angle)
            pts.append(QtCore.QPointF(px, py))
        path = QtGui.QPainterPath()
        # Closed quadratic midpoint spline for silky smooth petals at any size
        mid0 = QtCore.QPointF((pts[-1].x() + pts[0].x()) * 0.5, (pts[-1].y() + pts[0].y()) * 0.5)
        path.moveTo(mid0)
        for i in range(steps):
            p0 = pts[i]
            p1 = pts[(i + 1) % steps]
            mid = QtCore.QPointF((p0.x() + p1.x()) * 0.5, (p0.y() + p1.y()) * 0.5)
            path.quadTo(p0, mid)
        path.closeSubpath()
        p.fillPath(path, qcol("primary"))


class M3ProgressTrack(QtWidgets.QWidget):
    """Flat tonal M3 linear progress track (pill caps, zero border)."""

    def __init__(self, parent: Optional[QtWidgets.QWidget] = None):
        super().__init__(parent)
        self._value = 0.0
        self.setFixedHeight(8)

    def set_value(self, frac: float):
        self._value = max(0.0, min(1.0, frac))
        self.update()

    def paintEvent(self, _e):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
        r = QtCore.QRectF(self.rect())
        p.fillPath(pill_path(r, 4.0), qcol("surface_container_highest"))
        fw = r.width() * self._value
        if fw >= 6.0:
            p.fillPath(pill_path(QtCore.QRectF(r.left(), r.top(), fw, r.height()), 4.0), qcol("primary"))


class SegmentedGroupCard(QtWidgets.QWidget):
    """Rule #9: 2-column × 4-row segmented card grid (18px outer / 8px inner / 3px gaps, zero lines)."""

    def __init__(self, items: List[Tuple[str, str, str]], parent: Optional[QtWidgets.QWidget] = None):
        super().__init__(parent)
        self.items = items  # (title, desc, dot_role)
        self.setFixedHeight(238)

    def paintEvent(self, _e):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QtGui.QPainter.RenderHint.TextAntialiasing, True)

        gap = 3.0
        col_gap = 8.0
        cols, rows = 2, 4
        cw = (self.width() - col_gap) / cols
        rh = (self.height() - gap * (rows - 1)) / rows
        f_title = make_font(14, medium=True)
        f_desc = make_font(12, medium=False)

        for i, (title, desc, dot_role) in enumerate(self.items):
            col = i // rows
            row = i % rows
            x = col * (cw + col_gap)
            y = row * (rh + gap)
            rect = QtCore.QRectF(x, y, cw, rh)
            top_r = 18.0 if row == 0 else 8.0
            bot_r = 18.0 if row == rows - 1 else 8.0
            p.fillPath(rounded_rect_path(rect, top_r, top_r, bot_r, bot_r), qcol("surface_container"))

            dot = QtCore.QRectF(rect.left() + 18.0, rect.center().y() - 4.0, 8.0, 8.0)
            p.fillPath(pill_path(dot, 4.0), qcol(dot_role))

            tx = dot.right() + 12.0
            tw = rect.right() - tx - 14.0
            optical_center_text(p, QtCore.QRectF(tx, rect.top() + 8.0, tw, 22.0), title, f_title, qcol("on_surface"), align_left=True)
            optical_center_text(p, QtCore.QRectF(tx, rect.top() + 30.0, tw, 18.0), desc, f_desc, qcol("on_surface_variant"), align_left=True)


class TonalCard(QtWidgets.QFrame):
    """Borderless M3 tonal container card."""

    def __init__(self, role: str = "surface_container", radius: int = 12, parent: Optional[QtWidgets.QWidget] = None):
        super().__init__(parent)
        self._role = role
        self._radius = float(radius)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_StyledBackground, False)

    def paintEvent(self, _e):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
        p.fillPath(pill_path(QtCore.QRectF(self.rect()), self._radius), qcol(self._role))


class StepChip(QtWidgets.QWidget):
    """M3 Chip (8px radius, tonal, label-medium 12px/500)."""

    def __init__(self, text: str = "", parent: Optional[QtWidgets.QWidget] = None):
        super().__init__(parent)
        self._text = text
        self.setFixedHeight(26)

    def set_text(self, text: str):
        self._text = text
        fm = QtGui.QFontMetricsF(make_font(12, medium=True))
        self.setFixedWidth(int(math.ceil(fm.horizontalAdvance(text) + 20.0)))
        self.update()

    def paintEvent(self, _e):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QtGui.QPainter.RenderHint.TextAntialiasing, True)
        p.fillPath(pill_path(QtCore.QRectF(self.rect()), 8.0), qcol("surface_container_high"))
        optical_center_text(p, QtCore.QRectF(self.rect()), self._text, make_font(12, medium=True), qcol("on_surface_variant"))


# ---- Background Worker ----


class InstallWorker(QtCore.QThread):
    progress = QtCore.pyqtSignal(float, str)
    finished_result = QtCore.pyqtSignal(dict)

    def __init__(self, mode: str, kwargs: dict):
        super().__init__()
        self.mode = mode
        self.kwargs = kwargs

    def run(self):
        fn = core.install_suite if self.mode == "install" else core.uninstall_suite
        res = fn(progress=lambda p, m: self.progress.emit(p, m), **self.kwargs)
        self.finished_result.emit(res)


# ---- Main Window ----


def tr(lang: str, zh: str, en: str) -> str:
    return zh if lang == "zh" else en


class InstallerWindow(QtWidgets.QMainWindow):
    def __init__(self, initial_root: Optional[Path] = None, ui_lang: Optional[str] = None):
        super().__init__()
        self.bundle = core.bundle_root()
        self.manifest = core.load_manifest(self.bundle)
        self.model_info = (self.manifest.get("models") or [None])[0]
        self.ui_lang = ui_lang or core.system_lang()
        self.names_lang = "system"
        self.params_lang = "system"
        self.target_dir = initial_root or core.default_target_dir()
        self.state = core.detect_state(self.target_dir, self.manifest)
        if self.state["installed"]:
            self.names_lang = self.state["namesLanguage"]
            self.params_lang = self.state["paramsLanguage"]

        self.selected_ids = {e["id"] for e in self.manifest["effects"]}
        self.active_group_filter = "all"
        self.download_model = True
        self.mirror_mode = "auto"
        self.step = 0
        self.working = False
        self.outcome = "working"
        self.last_was_uninstall = False
        self.last_result: dict = {}
        self.worker: Optional[InstallWorker] = None
        self._loader: Optional[M3PetalLoader] = None

        self.setWindowTitle(f"MOS Suite v{self.manifest['suiteVersion']}")
        self.resize(920, 704)
        self.setMinimumSize(840, 680)
        self.setStyleSheet(
            f"QMainWindow {{ background: {T['surface']}; }}"
            f"QWidget {{ color: {T['on_surface']}; }}"
            "QLabel { background: transparent; border: none; }"
            f"QScrollArea {{ background: transparent; border: none; }}"
            "QScrollBar:vertical { background: transparent; width: 8px; margin: 4px 0; }"
            f"QScrollBar::handle:vertical {{ background: {T['outline_variant']}; border-radius: 4px; min-height: 28px; }}"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }"
            "QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }"
        )

        logo_path = self.bundle / "assets" / "logo.png"
        if logo_path.is_file():
            self.setWindowIcon(QtGui.QIcon(str(logo_path)))

        self._build_shell()
        self._show_step(0, snap=True)

    def _t(self, zh: str, en: str) -> str:
        return tr(self.ui_lang, zh, en)

    def _lbl(self, text: str, px: int = 14, medium: bool = False, role: str = "on_surface", wrap: bool = False) -> QtWidgets.QLabel:
        l = QtWidgets.QLabel(text)
        l.setFont(make_font(px, medium=medium))
        l.setStyleSheet(f"color: {T[role]}; background: transparent; border: none;")
        l.setWordWrap(wrap)
        return l

    def _build_shell(self):
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        root_lay = QtWidgets.QHBoxLayout(central)
        root_lay.setContentsMargins(0, 0, 0, 0)
        root_lay.setSpacing(0)

        # Left Expanded Navigation Rail (pure tonal surface_container_low, zero border)
        self.rail = M3NavRail()
        self.rail.step_clicked.connect(self._on_rail_click)
        r_lay = QtWidgets.QVBoxLayout(self.rail)
        r_lay.setContentsMargins(18, 22, 18, 20)
        r_lay.setSpacing(0)

        brand = QtWidgets.QHBoxLayout()
        brand.setSpacing(10)
        logo_lbl = QtWidgets.QLabel()
        logo_path = self.bundle / "assets" / "logo.png"
        if logo_path.is_file():
            pix = QtGui.QPixmap(str(logo_path)).scaled(
                34, 34, QtCore.Qt.AspectRatioMode.KeepAspectRatio, QtCore.Qt.TransformationMode.SmoothTransformation
            )
            logo_lbl.setPixmap(pix)
        brand.addWidget(logo_lbl)
        bt = QtWidgets.QVBoxLayout()
        bt.setSpacing(1)
        self.lbl_brand_title = self._lbl("", px=16, medium=True, role="on_surface")
        self.lbl_brand_sub = self._lbl("", px=12, medium=False, role="on_surface_variant")
        bt.addWidget(self.lbl_brand_title)
        bt.addWidget(self.lbl_brand_sub)
        brand.addLayout(bt, 1)
        r_lay.addLayout(brand)
        r_lay.addStretch(1)

        # Bottom UI Language Connected Choices
        lang_row = QtWidgets.QHBoxLayout()
        lang_row.setSpacing(6)
        self.btn_ui_zh = M3ChoicePill("中文", height=32, compact=True)
        self.btn_ui_en = M3ChoicePill("EN", height=32, compact=True)
        self.btn_ui_zh.clicked.connect(lambda: self._switch_ui_lang("zh"))
        self.btn_ui_en.clicked.connect(lambda: self._switch_ui_lang("en"))
        lang_row.addWidget(self.btn_ui_zh, 1)
        lang_row.addWidget(self.btn_ui_en, 1)
        r_lay.addLayout(lang_row)
        root_lay.addWidget(self.rail)

        # Right area
        right = QtWidgets.QWidget()
        right_lay = QtWidgets.QVBoxLayout(right)
        right_lay.setContentsMargins(0, 0, 0, 0)
        right_lay.setSpacing(0)

        top_bar = QtWidgets.QWidget()
        top_bar.setFixedHeight(52)
        tb = QtWidgets.QHBoxLayout(top_bar)
        tb.setContentsMargins(24, 16, 24, 4)
        self.step_chip = StepChip()
        tb.addWidget(self.step_chip)
        tb.addStretch(1)
        tb.addWidget(self._lbl(f"v{self.manifest['suiteVersion']} · Linux", px=12, medium=True, role="outline"))
        right_lay.addWidget(top_bar)

        self.stack = QtWidgets.QStackedWidget()
        right_lay.addWidget(self.stack, 1)

        # Borderless footer (spacing + tonal hierarchy instead of divider line)
        footer = QtWidgets.QWidget()
        footer.setFixedHeight(76)
        fl = QtWidgets.QHBoxLayout(footer)
        fl.setContentsMargins(24, 16, 24, 20)
        fl.setSpacing(10)

        self.btn_back = M3Button("", style="text")
        self.btn_back.clicked.connect(self._on_back)
        fl.addWidget(self.btn_back)

        self.btn_secondary = M3Button("", style="text")
        self.btn_secondary.clicked.connect(self._on_secondary)
        fl.addWidget(self.btn_secondary)

        fl.addStretch(1)

        self.btn_primary = M3Button("", style="filled")
        self.btn_primary.clicked.connect(self._on_primary)
        fl.addWidget(self.btn_primary)

        right_lay.addWidget(footer)
        root_lay.addWidget(right, 1)

    def _refresh_chrome(self, snap: bool = False):
        self.lbl_brand_title.setText(self._t("MOS 套件", "MOS Suite"))
        self.lbl_brand_sub.setText(self._t("EffectCraft v2.0", "EffectCraft v2.0"))
        self.rail.labels = [
            self._t("欢迎", "Welcome"),
            self._t("语言设置", "Language"),
            self._t("选择效果", "Effects"),
            self._t("安装位置", "Location"),
            self._t("安装", "Install"),
        ]
        self.rail.locked = self.working
        self.rail.set_active(self.step, snap=snap)

        self.btn_ui_zh.set_selected(self.ui_lang == "zh", snap=snap)
        self.btn_ui_en.set_selected(self.ui_lang == "en", snap=snap)
        self.btn_ui_zh.setEnabled(not self.working)
        self.btn_ui_en.setEnabled(not self.working)

        if self.step < 4:
            self.step_chip.setVisible(True)
            self.step_chip.set_text(self._t(f"步骤 {self.step + 1} / 4", f"Step {self.step + 1} of 4"))
        else:
            self.step_chip.setVisible(False)

    def _switch_ui_lang(self, code: str):
        if self.working or self.ui_lang == code:
            return
        self.ui_lang = code
        self._show_step(self.step, snap=True)

    def _on_rail_click(self, idx: int):
        if self.working or idx >= 4 or idx == self.step:
            return
        self._show_step(idx)

    def _show_step(self, idx: int, snap: bool = False):
        if self._loader is not None:
            self._loader.stop()
            self._loader = None
        self.step = idx
        while self.stack.count():
            w = self.stack.widget(0)
            self.stack.removeWidget(w)
            w.deleteLater()

        page = QtWidgets.QWidget()
        if idx == 0:
            self._build_welcome(page)
        elif idx == 1:
            self._build_language(page)
        elif idx == 2:
            self._build_effects(page)
        elif idx == 3:
            self._build_location(page)
        else:
            self._build_install_page(page)
        self.stack.addWidget(page)
        self._refresh_chrome(snap=snap)
        self._update_footer()

    def _update_footer(self):
        self.btn_back.setVisible(False)
        self.btn_secondary.setVisible(False)
        self.btn_primary.setVisible(True)
        self.btn_primary.setEnabled(True)

        if self.step == 0:
            self.btn_primary.setText(self._t("开始配置 →", "Get started →"))
            if self.state["installed"]:
                self.btn_secondary.setVisible(True)
                self.btn_secondary.set_style_role("text")
                self.btn_secondary.setText(self._t("卸载已安装", "Uninstall"))
        elif self.step == 1:
            self.btn_back.setVisible(True)
            self.btn_back.setText(self._t("← 上一步", "← Back"))
            self.btn_primary.setText(self._t("下一步 →", "Next →"))
        elif self.step == 2:
            self.btn_back.setVisible(True)
            self.btn_back.setText(self._t("← 上一步", "← Back"))
            self.btn_primary.setText(self._t("下一步 →", "Next →"))
            self.btn_primary.setEnabled(len(self.selected_ids) > 0)
        elif self.step == 3:
            self.btn_back.setVisible(True)
            self.btn_back.setText(self._t("← 上一步", "← Back"))
            self.btn_primary.setText(self._t("应用并安装", "Apply & install") if self.state["installed"] else self._t("开始安装", "Install"))
            self.btn_primary.setEnabled(len(self.selected_ids) > 0)
        else:
            if self.outcome == "working":
                self.btn_primary.setVisible(False)
            elif self.outcome == "done":
                self.btn_secondary.setVisible(not self.last_was_uninstall)
                self.btn_secondary.set_style_role("tonal")
                self.btn_secondary.setText(self._t("打开目录", "Open folder"))
                self.btn_primary.setText(self._t("完成", "Done"))
            else:
                self.btn_back.setVisible(True)
                self.btn_back.setText(self._t("← 上一步", "← Back"))
                self.btn_primary.setText(self._t("重试", "Retry"))

    def _on_back(self):
        if self.working:
            return
        self._show_step(3 if self.step == 4 else max(0, self.step - 1))

    def _on_secondary(self):
        if self.working:
            return
        if self.step == 0 and self.state["installed"]:
            dlg = QtWidgets.QMessageBox(self)
            dlg.setWindowTitle(self._t("卸载 MOS 套件？", "Uninstall MOS Suite?"))
            dlg.setText(self._t(
                f"将移除全部 {len(self.manifest['effects'])} 个效果、随附脚本、AI 模型 worker 与语言配置；models/ 中已下载的模型文件会保留。",
                f"Removes all {len(self.manifest['effects'])} effects, scripts, AI model workers and config. Downloaded models in models/ are kept.",
            ))
            dlg.setStandardButtons(QtWidgets.QMessageBox.StandardButton.Yes | QtWidgets.QMessageBox.StandardButton.No)
            if dlg.exec() == QtWidgets.QMessageBox.StandardButton.Yes:
                self._start_uninstall()
        elif self.step == 4 and self.outcome == "done":
            subprocess.Popen(["xdg-open", str(self.target_dir)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def _on_primary(self):
        if self.working:
            return
        if self.step < 3:
            self._show_step(self.step + 1)
        elif self.step == 3:
            self._start_install()
        elif self.step == 4:
            if self.outcome == "done":
                self.close()
            else:
                self._start_uninstall() if self.last_was_uninstall else self._start_install()

    # ---------------- Page 0: Welcome ----------------

    def _build_welcome(self, page: QtWidgets.QWidget):
        lay = QtWidgets.QVBoxLayout(page)
        lay.setContentsMargins(24, 16, 24, 12)
        lay.setSpacing(16)

        lay.addWidget(self._lbl(self._t("欢迎使用 MOS 效果套件 v2.0.0", "Welcome to MOS Effects Suite v2.0.0"), px=24, medium=True))
        lay.addWidget(self._lbl(
            self._t(
                "包含 39 款专为 EffectCraft 打造的开源效果（34 个 Rust 外部助手 + 5 个 WASM），重新整理为 8 大分组；"
                "已移除「MOS 效果」与「MOS 液态」，并将「镜头光晕」并入「光工厂」v1.1.0。",
                "39 open-source effects built for EffectCraft (34 Rust external helpers + 5 WASM) across 8 groups. "
                "MOS Effects and MOS Liquid are merged out, and Optical Flares is merged into Light Factory v1.1.0.",
            ),
            px=14, role="on_surface_variant", wrap=True,
        ))

        groups = [
            ("MOS 3D (3)", self._t("消散、Mir、Particular（交互 UI）", "Dissolve, Mir, Particular (UI)"), "primary"),
            ("MOS 修复 (2)" if self.ui_lang == "zh" else "MOS Repair (2)", self._t("去带、去闪烁", "Deband, Deflicker"), "secondary"),
            ("MOS 光效 (4)" if self.ui_lang == "zh" else "MOS Light (4)", self._t("深层辉光、光工厂、扫光、射光", "Deep Glow, Light Factory, Sweep, Shine"), "tertiary"),
            ("MOS 形变 (8)" if self.ui_lang == "zh" else "MOS Deform (8)", self._t("抖动、收缩、涟漪、雨滴、透镜…", "Shake, Warp, Ripple, Rain, Lens…"), "primary"),
            ("MOS 模糊 (5)" if self.ui_lang == "zh" else "MOS Blur (5)", self._t("模糊、散景、方向、径向、Z 模糊", "Blur, Bokeh, Dir, Radial, Z-Blur"), "secondary"),
            ("MOS 视效 (6)" if self.ui_lang == "zh" else "MOS VFX (6)", self._t("阴影、灯光混合、打光、光影重构", "Shadow, Light Mix, Rim, Relight"), "tertiary"),
            ("MOS 调色 (3)" if self.ui_lang == "zh" else "MOS Color (3)", self._t("调色台、Looks（三路色轮）、鲜艳", "Colorista, Looks (wheels), Vibrance"), "primary"),
            ("MOS 风格化 (8)" if self.ui_lang == "zh" else "MOS Stylize (8)", self._t("半调、像素排序、色调分离、Twitch…", "Halftone, Pixel Sort, Posterize, Twitch…"), "secondary"),
        ]
        lay.addWidget(SegmentedGroupCard(groups))

        banner = TonalCard(role="primary_container" if self.state["installed"] else "surface_container_low", radius=12)
        bl = QtWidgets.QHBoxLayout(banner)
        bl.setContentsMargins(18, 14, 18, 14)
        if self.state["installed"]:
            n_lbl = self._t("中文" if core.resolve_names(self.state["namesLanguage"]) == "zh" else "英文",
                            "Chinese" if core.resolve_names(self.state["namesLanguage"]) == "zh" else "English")
            p_lbl = self._t("中文" if core.resolve_params(self.state["paramsLanguage"]) == "zh" else "English",
                            "Chinese" if core.resolve_params(self.state["paramsLanguage"]) == "zh" else "English")
            msg = self._t(f"检测到已安装 v{self.state['suiteVersion'] or '1.x'}（名称：{n_lbl} · 参数：{p_lbl}）",
                          f"Detected v{self.state['suiteVersion'] or '1.x'} (names: {n_lbl} · params: {p_lbl})")
            b_role = "on_primary_container"
        else:
            msg = self._t(f"尚未安装 · 默认目标：{self.target_dir}", f"Not installed yet · Default target: {self.target_dir}")
            b_role = "on_surface_variant"
        bl.addWidget(self._lbl(msg, px=14, role=b_role, wrap=True))
        lay.addWidget(banner)

        lay.addWidget(self._lbl(
            self._t(
                "说明：mos_particular / mos_looks / mos_调色台 的交互 UI 需配合 EffectCraft-m；官方 0.27.0 将回退为普通控件。",
                "Note: Interactive UIs in particular / looks / colorista require EffectCraft-m; official 0.27.0 falls back to standard controls.",
            ),
            px=12, role="on_surface_variant", wrap=True,
        ))
        lay.addStretch(1)

    # ---------------- Page 1: Language ----------------

    def _build_language(self, page: QtWidgets.QWidget):
        lay = QtWidgets.QVBoxLayout(page)
        lay.setContentsMargins(24, 16, 24, 12)
        lay.setSpacing(16)

        lay.addWidget(self._lbl(self._t("选择效果语言", "Choose effect languages"), px=24, medium=True))
        lay.addWidget(self._lbl(
            self._t("分开设置效果面板中的分组/效果名语言，以及右侧控件栏里的参数语言。",
                    "Set Effects panel display names and parameter controls independently."),
            px=14, role="on_surface_variant", wrap=True,
        ))

        self.name_pills: Dict[str, M3ChoicePill] = {}
        c1 = TonalCard(role="surface_container", radius=16)
        l1 = QtWidgets.QVBoxLayout(c1)
        l1.setContentsMargins(20, 16, 20, 16)
        l1.setSpacing(12)
        l1.addWidget(self._lbl(self._t("效果名称", "Effect names"), px=14, medium=True))
        r1 = QtWidgets.QHBoxLayout()
        r1.setSpacing(8)
        for val, txt in (("system", self._t("跟随系统", "System")), ("en", "English")):
            b = M3ChoicePill(txt, height=40)
            b.clicked.connect(lambda _=False, v=val: self._set_names_lang(v))
            r1.addWidget(b, 1)
            self.name_pills[val] = b
        l1.addLayout(r1)
        l1.addWidget(self._lbl(self._t("决定效果栏里的分组名与效果名；选「跟随系统」时跟随 Linux 语言环境。", "Controls group and effect names in the Effects panel."), px=12, role="on_surface_variant"))
        lay.addWidget(c1)

        self.param_pills: Dict[str, M3ChoicePill] = {}
        c2 = TonalCard(role="surface_container", radius=16)
        l2 = QtWidgets.QVBoxLayout(c2)
        l2.setContentsMargins(20, 16, 20, 16)
        l2.setSpacing(12)
        l2.addWidget(self._lbl(self._t("参数语言", "Parameter language"), px=14, medium=True))
        r2 = QtWidgets.QHBoxLayout()
        r2.setSpacing(8)
        for val, txt in (("system", self._t("跟随系统", "System")), ("zh", "中文"), ("en", "English")):
            b = M3ChoicePill(txt, height=40)
            b.clicked.connect(lambda _=False, v=val: self._set_params_lang(v))
            r2.addWidget(b, 1)
            self.param_pills[val] = b
        l2.addLayout(r2)
        l2.addWidget(self._lbl(self._t("决定效果控件里的参数名与下拉选项。", "Controls parameter labels and dropdown options."), px=12, role="on_surface_variant"))
        lay.addWidget(c2)

        prev = TonalCard(role="surface_container_low", radius=12)
        pl = QtWidgets.QHBoxLayout(prev)
        pl.setContentsMargins(18, 14, 18, 14)
        pl.setSpacing(12)
        pl.addWidget(self._lbl(self._t("面板预览", "Panel preview"), px=12, medium=True, role="primary"))
        self.lbl_preview = self._lbl("", px=14, role="on_surface")
        pl.addWidget(self.lbl_preview, 1)
        lay.addWidget(prev)
        lay.addStretch(1)
        self._refresh_lang_controls(snap=True)

    def _set_names_lang(self, val: str):
        self.names_lang = val
        self._refresh_lang_controls()

    def _set_params_lang(self, val: str):
        self.params_lang = val
        self._refresh_lang_controls()

    def _refresh_lang_controls(self, snap: bool = False):
        for v, b in self.name_pills.items():
            b.set_selected(self.names_lang == v, snap=snap)
        for v, b in self.param_pills.items():
            b.set_selected(self.params_lang == v, snap=snap)
        nr = core.resolve_names(self.names_lang)
        pr = core.resolve_params(self.params_lang)
        grp = "MOS Light" if nr == "en" else "MOS 光效"
        eff = "mos_lightfactory" if nr == "en" else "mos_光工厂"
        samp = "光源模式 · 虹膜光斑 · 镜头脏污" if pr == "zh" else "Source Mode · Iris Ghosts · Lens Dirt"
        self.lbl_preview.setText(f"{grp}  ▸  {eff}   ({samp})")

    # ---------------- Page 2: Effects ----------------

    def _build_effects(self, page: QtWidgets.QWidget):
        lay = QtWidgets.QVBoxLayout(page)
        lay.setContentsMargins(24, 16, 24, 8)
        lay.setSpacing(12)

        hdr = QtWidgets.QHBoxLayout()
        hdr.addWidget(self._lbl(self._t("选择要安装的效果", "Select effects to install"), px=24, medium=True))
        hdr.addStretch(1)
        self.lbl_count = self._lbl("", px=12, medium=True, role="primary")
        hdr.addWidget(self.lbl_count)
        self.btn_toggle_all = M3Button("", style="text", height=32)
        self.btn_toggle_all.clicked.connect(self._toggle_all_effects)
        hdr.addWidget(self.btn_toggle_all)
        lay.addLayout(hdr)

        # Group filter chips (independent morphing choice pills per Rule #3)
        chips_row = QtWidgets.QHBoxLayout()
        chips_row.setSpacing(6)
        self.chip_pills: Dict[str, M3ChoicePill] = {}
        total_eff = len(self.manifest["effects"])
        filters = [("all", self._t(f"全部 ({total_eff})", f"All ({total_eff})"))]
        for g in self.manifest["groups"]:
            filters.append((g["id"], (g["nameZh"] if self.ui_lang == "zh" else g["nameEn"]).replace("MOS ", "")))
        for gid, glbl in filters:
            cp = M3ChoicePill(glbl, height=32, compact=True)
            cp.clicked.connect(lambda _=False, x=gid: self._set_group_filter(x))
            chips_row.addWidget(cp)
            self.chip_pills[gid] = cp
        chips_row.addStretch(1)
        lay.addLayout(chips_row)

        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        self.eff_container = QtWidgets.QWidget()
        self.eff_container.setStyleSheet("background: transparent;")
        self.eff_grid = QtWidgets.QGridLayout(self.eff_container)
        # Breathing margin top=8 so first row never hugs filter bar (Rule #1.1)
        self.eff_grid.setContentsMargins(0, 8, 8, 12)
        self.eff_grid.setHorizontalSpacing(10)
        self.eff_grid.setVerticalSpacing(8)
        scroll.setWidget(self.eff_container)
        lay.addWidget(scroll, 1)

        self._populate_effect_cards(snap=True)

    def _set_group_filter(self, gid: str):
        self.active_group_filter = gid
        self._populate_effect_cards(snap=False)

    def _populate_effect_cards(self, snap: bool = False):
        for gid, cp in self.chip_pills.items():
            cp.set_selected(gid == self.active_group_filter, snap=snap)

        while self.eff_grid.count():
            item = self.eff_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        names_res = core.resolve_names(self.names_lang)
        gmap = {g["id"]: (g["nameEn"] if names_res == "en" else g["nameZh"]) for g in self.manifest["groups"]}
        visible = [e for e in self.manifest["effects"] if self.active_group_filter == "all" or e["group"] == self.active_group_filter]
        self.effect_cards: List[M3EffectCard] = []
        for idx, eff in enumerate(visible):
            card = M3EffectCard(eff, gmap[eff["group"]], eff["id"] in self.state["installedIds"], self.ui_lang, names_res)
            card.set_selected(eff["id"] in self.selected_ids, emit=False, snap=True)
            card.toggled.connect(self._on_card_toggled)
            self.eff_grid.addWidget(card, idx // 2, idx % 2)
            self.effect_cards.append(card)
        self.eff_grid.setRowStretch((len(visible) + 1) // 2 + 1, 1)
        self._refresh_effect_counts()

    def _on_card_toggled(self, eff_id: str, val: bool):
        if val:
            self.selected_ids.add(eff_id)
        else:
            self.selected_ids.discard(eff_id)
        self._refresh_effect_counts()
        self._update_footer()

    def _toggle_all_effects(self):
        total = len(self.manifest["effects"])
        if len(self.selected_ids) < total:
            self.selected_ids = {e["id"] for e in self.manifest["effects"]}
        else:
            self.selected_ids.clear()
        for c in self.effect_cards:
            c.set_selected(c.eff_id in self.selected_ids, emit=False)
        self._refresh_effect_counts()
        self._update_footer()

    def _refresh_effect_counts(self):
        total = len(self.manifest["effects"])
        n = len(self.selected_ids)
        self.lbl_count.setText(self._t(f"已选 {n} / {total}", f"{n} / {total} selected"))
        self.btn_toggle_all.setText(self._t("全选", "Select all") if n < total else self._t("全不选", "Clear"))

    # ---------------- Page 3: Location & AI Depth Model ----------------

    def _build_location(self, page: QtWidgets.QWidget):
        lay = QtWidgets.QVBoxLayout(page)
        lay.setContentsMargins(24, 12, 24, 8)
        lay.setSpacing(12)

        lay.addWidget(self._lbl(self._t("确认安装位置与选项", "Confirm location & options"), px=24, medium=True))
        lay.addWidget(self._lbl(
            self._t("仅写入目标目录下的 Plug-ins、helpers、Scripts 与 models，不会改动其他插件或工程文件。",
                    "Writes only into Plug-ins, helpers, Scripts and models inside the target folder."),
            px=14, role="on_surface_variant", wrap=True,
        ))

        loc_card = TonalCard(role="surface_container", radius=16)
        ll = QtWidgets.QVBoxLayout(loc_card)
        ll.setContentsMargins(20, 14, 20, 14)
        ll.setSpacing(8)
        ll.addWidget(self._lbl(self._t("目标文件夹（EffectCraftData 或配置目录）", "Target folder (EffectCraftData or config dir)"), px=14, medium=True))

        row = QtWidgets.QHBoxLayout()
        row.setSpacing(10)
        # Filled text input (Rule #1, 4dp radius per M3 spec, zero side borders)
        self.edit_path = QtWidgets.QLineEdit(str(self.target_dir))
        self.edit_path.setFont(make_font(14, medium=False))
        self.edit_path.setFixedHeight(40)
        self.edit_path.setStyleSheet(
            f"QLineEdit {{ background: {T['surface_container_highest']}; color: {T['on_surface']}; "
            f"border: none; border-radius: 4px; padding: 0 12px; }}"
            f"QLineEdit:focus {{ border-bottom: 2px solid {T['primary']}; }}"
        )
        self.edit_path.textChanged.connect(self._on_path_edited)
        row.addWidget(self.edit_path, 1)
        browse = M3Button(self._t("更改…", "Browse…"), style="tonal", height=40)
        browse.clicked.connect(self._browse_dir)
        row.addWidget(browse)
        ll.addLayout(row)

        self.lbl_path_status = self._lbl("", px=12, role="on_surface_variant")
        ll.addWidget(self.lbl_path_status)
        lay.addWidget(loc_card)

        sum_card = TonalCard(role="surface_container_low", radius=16)
        sl = QtWidgets.QVBoxLayout(sum_card)
        sl.setContentsMargins(20, 14, 20, 14)
        sl.setSpacing(6)
        sl.addWidget(self._lbl(self._t("安装摘要", "Summary"), px=14, medium=True, role="primary"))
        nr = core.resolve_names(self.names_lang)
        pr = core.resolve_params(self.params_lang)
        n_txt = self._t("中文" if nr == "zh" else "英文", "Chinese" if nr == "zh" else "English")
        p_txt = self._t("中文" if pr == "zh" else "English", "Chinese" if pr == "zh" else "English")
        sl.addWidget(self._lbl(self._t(f"语言配置：名称 {n_txt} · 参数 {p_txt}", f"Languages: names {n_txt} · params {p_txt}"), px=14))
        sel_effs = [e for e in self.manifest["effects"] if e["id"] in self.selected_ids]
        h_cnt = sum(1 for e in sel_effs if e["type"] == "helper")
        sl.addWidget(self._lbl(self._t(
            f"选中效果：{len(sel_effs)} 个（含 {h_cnt} 个外部助手；旧 mos_opticalflares 将自动停用）",
            f"Effects: {len(sel_effs)} selected ({h_cnt} helpers; legacy mos_opticalflares retired)",
        ), px=14))
        lay.addWidget(sum_card)

        m_card = TonalCard(role="surface_container", radius=16)
        ml = QtWidgets.QVBoxLayout(m_card)
        ml.setContentsMargins(20, 16, 20, 16)
        ml.setSpacing(8)
        ml.addWidget(self._lbl(self._t("AI 推理模型（深度 / 法线 / 抠像）", "AI inference models (Depth / Normal / Cutout)"), px=14, medium=True))

        self.chk_model = M3CheckTile(self._t(
            "同时在线下载 Depth Anything V2 Small（约 94.5 MB，SHA-256 校验）",
            "Download Depth Anything V2 Small (~94.5 MB, SHA-256 verified)",
        ))
        self.chk_model.setChecked(self.download_model)
        self.chk_model.toggled.connect(lambda v: setattr(self, "download_model", v))
        ml.addWidget(self.chk_model)

        self.lbl_model_status = self._lbl("", px=12, role="on_surface_variant", wrap=True)
        ml.addWidget(self.lbl_model_status)

        self.lbl_extra_models = self._lbl("", px=12, role="on_surface_variant", wrap=True)
        ml.addWidget(self.lbl_extra_models)

        self.mirror_row_widget = QtWidgets.QWidget()
        self.mirror_row_widget.setFixedHeight(40)
        sr = QtWidgets.QHBoxLayout(self.mirror_row_widget)
        sr.setContentsMargins(6, 2, 0, 2)
        sr.setSpacing(8)
        sr.addWidget(self._lbl(self._t("下载源", "Mirror"), px=12, medium=True, role="on_surface_variant"))
        self.mirror_pills: Dict[str, M3ChoicePill] = {}
        for val, lbl in (("auto", self._t("自动 (HF → 镜像)", "Auto (HF → Mirror)")), ("hf", "Hugging Face"), ("mirror", "hf-mirror")):
            mp = M3ChoicePill(lbl, height=34, compact=True)
            mp.clicked.connect(lambda _=False, v=val: self._set_mirror(v))
            sr.addWidget(mp)
            self.mirror_pills[val] = mp
        sr.addStretch(1)
        ml.addWidget(self.mirror_row_widget)

        if self.model_info:
            hint_lbl = self._lbl(
                self._t(
                    f"也可跳过，手动下载放到 <目标>/models/{self.model_info['filename']} 或运行 download-depth-model.sh。",
                    f"Or skip and place {self.model_info['filename']} in <target>/models/ or run download-depth-model.sh.",
                ),
                px=12, role="outline", wrap=True,
            )
            hint_lbl.setMinimumHeight(20)
            ml.addWidget(hint_lbl)
        m_card.setMinimumHeight(182)
        lay.addWidget(m_card)
        lay.addStretch(1)
        self._refresh_path_and_model_status()
        self._set_mirror(self.mirror_mode, snap=True)

    def _set_mirror(self, mode: str, snap: bool = False):
        self.mirror_mode = mode
        for v, b in self.mirror_pills.items():
            b.set_selected(mode == v, snap=snap)

    def _on_path_edited(self, txt: str):
        if txt.strip():
            self.target_dir = Path(txt.strip()).expanduser()
            self.state = core.detect_state(self.target_dir, self.manifest)
            self._refresh_path_and_model_status()

    def _browse_dir(self):
        d = QtWidgets.QFileDialog.getExistingDirectory(self, self._t("选择 EffectCraft 目录", "Select EffectCraft folder"), str(self.target_dir))
        if d:
            self.edit_path.setText(d)

    def _refresh_path_and_model_status(self):
        exists = (self.target_dir / "Plug-ins").is_dir() or (self.target_dir / "helpers").is_dir() or self.state["installed"]
        self.lbl_path_status.setText(
            self._t("已检测到 EffectCraft 目录", "Existing EffectCraft folder detected")
            if exists
            else self._t("该目录尚无配置，安装时将自动创建所需子文件夹", "Subfolders will be created automatically")
        )
        self.lbl_path_status.setStyleSheet(f"color: {T['primary' if exists else 'on_surface_variant']}; background: transparent;")

        if self.model_info and core.is_depth_model_valid(self.target_dir, self.model_info):
            self.lbl_model_status.setText(self._t("Depth Anything V2 Small：已就绪（SHA-256 校验通过）", "Depth Anything V2 Small: verified and ready"))
            self.lbl_model_status.setStyleSheet(f"color: {T['primary']}; background: transparent;")
            self.chk_model.setChecked(False)
            self.chk_model.setEnabled(False)
            self.mirror_row_widget.setVisible(False)
        else:
            self.lbl_model_status.setText(self._t("需要 Python 3 + onnxruntime + numpy（自动探测或通过 MOS_DEPTH_PYTHON 指定）。", "Requires Python 3 + onnxruntime + numpy (auto-detected or via MOS_DEPTH_PYTHON)."))
            self.lbl_model_status.setStyleSheet(f"color: {T['on_surface_variant']}; background: transparent;")
            self.chk_model.setEnabled(True)
            self.mirror_row_widget.setVisible(True)

        # Report all other AI models (depth base, Metric3D normal, cutout)
        if hasattr(self, "lbl_extra_models"):
            lines = []
            models_dir = self.target_dir / "models"
            for m_info in self.manifest.get("models", [])[1:]:
                fn = m_info["filename"]
                nm = m_info["nameZh"] if self.ui_lang == "zh" else m_info["nameEn"]
                ok = (models_dir / fn).is_file()
                tag = self._t("已就绪", "ready") if ok else self._t("未安装（可手动放入 models/）", "not installed (optional, place in models/)")
                lines.append(f"• {nm}: {tag}")
            cutout_candidates = ("birefnet-general-lite.onnx", "isnet-anime.onnx", "u2netp.onnx", "u2net.onnx")
            found_cutout = [fn for fn in cutout_candidates if (models_dir / fn).is_file()]
            c_name = self._t("抠像模型（mos_抠像）", "Cutout models (mos_cutout)")
            if found_cutout:
                lines.append(f"• {c_name}: {', '.join(found_cutout)}")
            else:
                lines.append(f"• {c_name}: " + self._t("自动探测系统/rembg/.u2net 或手动放入 models/", "auto-detected from rembg/.u2net or place in models/"))
            self.lbl_extra_models.setText("\n".join(lines))

    # ---------------- Page 4: Working / Done / Error ----------------

    def _build_install_page(self, page: QtWidgets.QWidget):
        lay = QtWidgets.QVBoxLayout(page)
        lay.setContentsMargins(24, 24, 24, 24)
        lay.setSpacing(16)

        if self.outcome == "working":
            lay.addStretch(1)
            card = TonalCard(role="surface_container", radius=16)
            cl = QtWidgets.QVBoxLayout(card)
            cl.setContentsMargins(28, 28, 28, 28)
            cl.setSpacing(16)
            top = QtWidgets.QHBoxLayout()
            top.setSpacing(16)
            self._loader = M3PetalLoader(size=44)
            top.addWidget(self._loader)
            title = self._t("正在卸载 MOS 套件…" if self.last_was_uninstall else "正在安装 MOS 套件…",
                            "Uninstalling MOS Suite…" if self.last_was_uninstall else "Installing MOS Suite…")
            top.addWidget(self._lbl(title, px=22, medium=False), 1)
            cl.addLayout(top)
            self.prog_track = M3ProgressTrack()
            cl.addWidget(self.prog_track)
            self.lbl_prog = self._lbl(self._t("准备中…", "Preparing…"), px=14, role="on_surface_variant", wrap=True)
            cl.addWidget(self.lbl_prog)
            lay.addWidget(card)
            lay.addStretch(1)
        elif self.outcome == "done":
            lay.addStretch(1)
            badge = QtWidgets.QWidget()
            badge.setFixedSize(72, 72)

            class _Badge(QtWidgets.QWidget):
                def paintEvent(self_b, _e):
                    bp = QtGui.QPainter(self_b)
                    bp.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
                    br = QtCore.QRectF(self_b.rect())
                    bp.fillPath(pill_path(br, 36.0), qcol("primary_container"))
                    draw_rounded_check(bp, br.adjusted(16, 16, -16, -16), qcol("on_primary_container"), stroke_w=4.0, progress=1.0)

            b_wid = _Badge()
            b_wid.setFixedSize(72, 72)
            lay.addWidget(b_wid, 0, QtCore.Qt.AlignmentFlag.AlignHCenter)

            tl = self._lbl(self._t("卸载完成" if self.last_was_uninstall else "安装完成",
                                   "Uninstall complete" if self.last_was_uninstall else "Installation complete"), px=24, medium=True)
            tl.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
            lay.addWidget(tl)

            dbody = (
                self._t("已清理插件、随附脚本与配置（保留 depth_anything_v2_small.onnx 模型）。",
                        "Removed plug-ins, scripts and config (depth_anything_v2_small.onnx kept).")
                if self.last_was_uninstall
                else self._t(
                    f"已成功安装 {self.last_result.get('installedCount', 0)} 个效果到 {self.last_result.get('root', '')}，请重启 EffectCraft。",
                    f"Installed {self.last_result.get('installedCount', 0)} effect(s) into {self.last_result.get('root', '')}. Restart EffectCraft.",
                )
            )
            bl = self._lbl(dbody, px=14, role="on_surface_variant", wrap=True)
            bl.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
            lay.addWidget(bl)

            if not self.last_was_uninstall:
                tips = []
                if self.last_result.get("installedAnyHelper"):
                    tips.append(self._t("若在已打开的 EffectCraft 中刷新助手，执行「效果 ▸ 扫描效果辅助程序…」并确认已允许脚本读写文件。",
                                        "Run Effects ▸ Scan Effect Helpers… inside an open window (enable script file access in Settings)."))
                    tips.append(self._t("mos_particular / mos_looks / mos_调色台 的交互 UI 需配合 EffectCraft-m；官方 0.27.0 回退为普通控件。",
                                        "Custom UIs in particular / looks / colorista require EffectCraft-m; official 0.27.0 falls back."))
                if self.last_result.get("installedAnyAiDepth"):
                    ms = self.last_result.get("modelStatus")
                    if ms in ("downloaded", "present"):
                        tips.append(self._t("AI 深度模型已就绪并通过 SHA-256 校验。", "AI depth model ready and SHA-256 verified."))
                    elif ms == "failed":
                        tips.append(self._t(f"AI 深度模型下载失败：{self.last_result.get('modelError', '')}；可稍后运行 download-depth-model.sh 或手动下载。",
                                            f"AI depth model download failed: {self.last_result.get('modelError', '')}; retry with download-depth-model.sh."))
                    else:
                        tips.append(self._t("未下载 AI 深度模型：可随时运行 download-depth-model.sh 或手动下载放入 models/。",
                                            "AI depth model skipped: run download-depth-model.sh or place it in models/ manually anytime."))
                if tips:
                    tcard = TonalCard(role="surface_container", radius=16)
                    tcl = QtWidgets.QVBoxLayout(tcard)
                    tcl.setContentsMargins(20, 16, 20, 16)
                    tcl.setSpacing(6)
                    for tip in tips:
                        tcl.addWidget(self._lbl(tip, px=12, role="on_surface_variant", wrap=True))
                    lay.addWidget(tcard)
            lay.addStretch(1)
        else:
            lay.addStretch(1)
            ecard = TonalCard(role="error_container", radius=16)
            el = QtWidgets.QVBoxLayout(ecard)
            el.setContentsMargins(24, 24, 24, 24)
            el.setSpacing(10)
            el.addWidget(self._lbl(self._t("卸载未完成" if self.last_was_uninstall else "安装未完成",
                                           "Uninstall failed" if self.last_was_uninstall else "Installation failed"), px=22, medium=True, role="on_error_container"))
            el.addWidget(self._lbl(self.last_result.get("error", ""), px=14, role="on_error_container", wrap=True))
            lay.addWidget(ecard)
            lay.addStretch(1)

    def _start_install(self):
        self.working = True
        self.last_was_uninstall = False
        self.outcome = "working"
        self._show_step(4)
        self.worker = InstallWorker("install", {
            "target_dir": self.target_dir,
            "selected_ids": sorted(self.selected_ids),
            "names_lang": self.names_lang,
            "params_lang": self.params_lang,
            "download_model": self.download_model,
            "mirror_mode": self.mirror_mode,
            "ui_lang": self.ui_lang,
            "bundle_dir": self.bundle,
        })
        self.worker.progress.connect(self._on_progress)
        self.worker.finished_result.connect(self._on_finished)
        self.worker.start()

    def _start_uninstall(self):
        self.working = True
        self.last_was_uninstall = True
        self.outcome = "working"
        self._show_step(4)
        self.worker = InstallWorker("uninstall", {
            "target_dir": self.target_dir,
            "ui_lang": self.ui_lang,
            "bundle_dir": self.bundle,
        })
        self.worker.progress.connect(self._on_progress)
        self.worker.finished_result.connect(self._on_finished)
        self.worker.start()

    def _on_progress(self, frac: float, msg: str):
        if hasattr(self, "prog_track"):
            self.prog_track.set_value(frac)
        if hasattr(self, "lbl_prog"):
            self.lbl_prog.setText(msg)

    def _on_finished(self, res: dict):
        self.working = False
        self.last_result = res
        self.state = core.detect_state(self.target_dir, self.manifest)
        self.outcome = "done" if res.get("ok") else "error"
        self._show_step(4)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="")
    ap.add_argument("--lang", default="")
    ap.add_argument("--screenshot-dir", default="")
    args = ap.parse_args()

    app = QtWidgets.QApplication(sys.argv)
    # Force Fusion so KDE Breeze never overrides QPainter/QSS geometry
    app.setStyle("Fusion")
    target = Path(args.dir).expanduser() if args.dir else None
    win = InstallerWindow(initial_root=target, ui_lang=args.lang or None)
    win.show()

    if args.screenshot_dir:
        out = Path(args.screenshot_dir)
        out.mkdir(parents=True, exist_ok=True)
        for _ in range(5):
            app.processEvents()
        for idx, name in [(0, "welcome"), (1, "language"), (2, "effects"), (3, "location")]:
            win._show_step(idx, snap=True)
            for _ in range(4):
                app.processEvents()
            win.grab().save(str(out / f"m3-setup-{name}.png"))
        # Also snapshot working page with low-petal morphing loader
        win.outcome = "working"
        win.last_was_uninstall = False
        win._show_step(4, snap=True)
        win._on_progress(0.64, "正在下载深度模型：60.5 / 94.5 MB（64% · 12.8 MB/s）")
        for _ in range(6):
            app.processEvents()
        win.grab().save(str(out / "m3-setup-working.png"))
        # And done page with rounded checkmark badge
        win.outcome = "done"
        win.last_result = {"installedCount": 39, "installedAnyHelper": True, "installedAnyAiDepth": True, "modelStatus": "downloaded", "root": str(win.target_dir)}
        win._show_step(4, snap=True)
        for _ in range(4):
            app.processEvents()
        win.grab().save(str(out / "m3-setup-done.png"))
        return 0

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
