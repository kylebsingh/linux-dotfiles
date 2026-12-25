"""Window-centered Wayland layer-shell HUD for Umbriel hold-to-quit.

Hides GTK4 LayerShell setup, Noctalia palette loading, monitor matching, and
clamped window-center positioning behind a small `HoldOverlay` controller.
"""

from __future__ import annotations

import contextlib
import ctypes
import dataclasses
from pathlib import Path
import time
import tomllib
from typing import Callable

PILL_WIDTH = 272
PILL_HEIGHT = 68
HINT_HIDE_MS = 380
NOCTALIA_THEME_PATH = Path.home() / ".config" / "umbriel" / "noctalia.toml"


@dataclasses.dataclass(frozen=True)
class WindowTarget:
    window_id: str
    app_id: str
    title: str
    output: str
    x: int
    y: int
    w: int
    h: int


@dataclasses.dataclass(frozen=True)
class OutputRect:
    name: str
    pos_x: int
    pos_y: int
    width: int
    height: int


@dataclasses.dataclass(frozen=True)
class OverlayPalette:
    background: str = "#211f1eff"
    text_primary: str = "#e7e1dfff"
    text_muted: str = "#d0c5bbff"
    error: str = "#ffb4abff"
    backdrop: str = "#4d463eff"
    border_focused: str = "#d5c4b2ff"


def compute_overlay_margins(
    window: WindowTarget,
    output: OutputRect | None,
    pill_w: int = PILL_WIDTH,
    pill_h: int = PILL_HEIGHT,
) -> tuple[int, int]:
    """Return clamped (left, top) output-local margins centering the pill on `window`."""
    local_x = window.x - output.pos_x if output is not None else window.x
    local_y = window.y - output.pos_y if output is not None else window.y

    left = local_x + (window.w - pill_w) // 2
    top = local_y + (window.h - pill_h) // 2

    if output is not None:
        left = max(0, min(left, max(0, output.width - pill_w)))
        top = max(0, min(top, max(0, output.height - pill_h)))
    else:
        left = max(0, left)
        top = max(0, top)
    return left, top


def format_app_label(app_id: str, title: str, max_len: int = 18) -> str:
    candidate = app_id.strip()
    if "." in candidate:
        candidate = candidate.rsplit(".", 1)[-1]
    if not candidate:
        candidate = title.strip()
    if not candidate:
        return ""
    if len(candidate) <= max_len:
        return candidate
    return candidate[: max_len - 1].rstrip() + "…"


def parse_hex_rgba(value: str, fallback: str, alpha_override: float | None = None) -> str:
    raw = value.strip().lstrip("#")
    if len(raw) not in (6, 8):
        raw = fallback.strip().lstrip("#")
    try:
        r = int(raw[0:2], 16)
        g = int(raw[2:4], 16)
        b = int(raw[4:6], 16)
        a = int(raw[6:8], 16) / 255.0 if len(raw) == 8 else 1.0
    except ValueError:
        return "rgba(33, 31, 30, 0.96)"
    if alpha_override is not None:
        a = alpha_override
    return f"rgba({r}, {g}, {b}, {a:.3f})"


def load_palette(theme_path: Path = NOCTALIA_THEME_PATH) -> OverlayPalette:
    defaults = OverlayPalette()
    try:
        raw = tomllib.loads(theme_path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return defaults

    colors = raw.get("colors")
    if not isinstance(colors, dict):
        return defaults
    border = colors.get("border")
    border_dict = border if isinstance(border, dict) else {}

    def pick(mapping: dict[str, object], key: str, fallback: str) -> str:
        val = mapping.get(key)
        return val if isinstance(val, str) and val.strip() else fallback

    return OverlayPalette(
        background=pick(colors, "background", defaults.background),
        text_primary=pick(colors, "text_primary", defaults.text_primary),
        text_muted=pick(colors, "text_muted", defaults.text_muted),
        error=pick(colors, "error", defaults.error),
        backdrop=pick(colors, "backdrop", defaults.backdrop),
        border_focused=pick(border_dict, "focused", defaults.border_focused),
    )


def build_css(palette: OverlayPalette) -> str:
    bg = parse_hex_rgba(palette.background, "#211f1e", alpha_override=0.95)
    border = parse_hex_rgba(palette.border_focused, "#d5c4b2", alpha_override=0.30)
    fg = parse_hex_rgba(palette.text_primary, "#e7e1df", alpha_override=1.0)
    muted = parse_hex_rgba(palette.text_muted, "#d0c5bb", alpha_override=0.82)
    accent = parse_hex_rgba(palette.error, "#ffb4ab", alpha_override=1.0)
    trough = parse_hex_rgba(palette.backdrop, "#4d463e", alpha_override=0.65)
    cancelled = parse_hex_rgba(palette.text_muted, "#d0c5bb", alpha_override=0.45)

    return f"""
window.hold-quit-window {{
    background-color: transparent;
    background-image: none;
    box-shadow: none;
}}

.hold-quit-card {{
    background-color: {bg};
    border: 1.5px solid {border};
    border-radius: 14px;
    padding: 12px 16px;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.42);
}}

.hold-quit-glyph {{
    color: {accent};
    font-size: 15px;
    font-weight: 700;
    margin-right: 6px;
}}

.hold-quit-title {{
    color: {fg};
    font-size: 13px;
    font-weight: 600;
}}

.hold-quit-app {{
    color: {muted};
    font-size: 11px;
    font-weight: 500;
}}

progressbar.hold-quit-bar trough {{
    min-height: 6px;
    border-radius: 999px;
    background-color: {trough};
    border: none;
}}

progressbar.hold-quit-bar progress {{
    min-height: 6px;
    border-radius: 999px;
    background-color: {accent};
    border: none;
}}

.hold-quit-card.cancelled .hold-quit-glyph {{
    color: {cancelled};
}}

.hold-quit-card.cancelled progressbar.hold-quit-bar progress {{
    background-color: {cancelled};
}}
"""


def _load_gtk():
    ctypes.CDLL("libgtk4-layer-shell.so")
    import gi

    gi.require_version("Gtk", "4.0")
    gi.require_version("Gdk", "4.0")
    gi.require_version("GLib", "2.0")
    gi.require_version("Pango", "1.0")
    gi.require_version("Gtk4LayerShell", "1.0")
    from gi.repository import Gdk, GLib, Gtk, Gtk4LayerShell, Pango

    return Gtk, Gdk, GLib, Pango, Gtk4LayerShell


class HoldOverlay:
    """GTK4 LayerShell overlay rendering a centered progress pill over a window."""

    def __init__(
        self,
        app: object,
        theme_path: Path = NOCTALIA_THEME_PATH,
    ) -> None:
        Gtk, Gdk, GLib, Pango, Gtk4LayerShell = _load_gtk()
        self._Gtk = Gtk
        self._Gdk = Gdk
        self._GLib = GLib
        self._Pango = Pango
        self._LayerShell = Gtk4LayerShell
        self._app = app
        self._theme_path = theme_path
        self._theme_mtime_ns: int = -1
        self._css_provider = Gtk.CssProvider()
        self._window = None
        self._card = None
        self._bar = None
        self._current_output: str = ""
        self._current_margins: tuple[int, int] = (-1, -1)
        self._hold_gen: int = 0
        self._tick_id: int = 0
        self._complete_timer_id: int = 0
        self._idle_finish_id: int = 0
        self._hide_timer_id: int = 0

        display = Gdk.Display.get_default()
        if display is not None:
            Gtk.StyleContext.add_provider_for_display(
                display,
                self._css_provider,
                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
            )
        self._refresh_theme()

    def _refresh_theme(self) -> None:
        try:
            mtime_ns = self._theme_path.stat().st_mtime_ns
        except OSError:
            mtime_ns = 0
        if mtime_ns == self._theme_mtime_ns:
            return
        self._theme_mtime_ns = mtime_ns
        css = build_css(load_palette(self._theme_path))
        self._css_provider.load_from_string(css)

    def _find_monitor(self, output_name: str):
        if not output_name:
            return None
        display = self._Gdk.Display.get_default()
        if display is None:
            return None
        monitors = display.get_monitors()
        for idx in range(monitors.get_n_items()):
            mon = monitors.get_item(idx)
            if mon is not None and mon.get_connector() == output_name:
                return mon
        return None

    def _clear_timers(self) -> None:
        if self._complete_timer_id:
            self._GLib.source_remove(self._complete_timer_id)
            self._complete_timer_id = 0
        if self._idle_finish_id:
            self._GLib.source_remove(self._idle_finish_id)
            self._idle_finish_id = 0
        if self._hide_timer_id:
            self._GLib.source_remove(self._hide_timer_id)
            self._hide_timer_id = 0
        if self._tick_id and self._window is not None:
            self._window.remove_tick_callback(self._tick_id)
            self._tick_id = 0

    def _apply_position(self, window: WindowTarget, output: OutputRect | None) -> None:
        if self._window is None:
            return
        LayerShell = self._LayerShell
        if window.output != self._current_output:
            monitor = self._find_monitor(window.output)
            if monitor is not None:
                LayerShell.set_monitor(self._window, monitor)
            self._current_output = window.output

        left, top = compute_overlay_margins(window, output, PILL_WIDTH, PILL_HEIGHT)
        if (left, top) != self._current_margins:
            LayerShell.set_margin(self._window, LayerShell.Edge.LEFT, left)
            LayerShell.set_margin(self._window, LayerShell.Edge.TOP, top)
            self._current_margins = (left, top)

    def _build_window(
        self,
        window: WindowTarget,
        output: OutputRect | None,
        *,
        cancelled: bool,
    ) -> None:
        self.hide()
        self._refresh_theme()

        Gtk = self._Gtk
        LayerShell = self._LayerShell
        Pango = self._Pango

        win = Gtk.Window(application=self._app)
        win.add_css_class("hold-quit-window")
        win.set_decorated(False)
        win.set_resizable(False)
        win.set_can_target(False)
        win.set_default_size(PILL_WIDTH, PILL_HEIGHT)

        LayerShell.init_for_window(win)
        LayerShell.set_layer(win, LayerShell.Layer.OVERLAY)
        LayerShell.set_keyboard_mode(win, LayerShell.KeyboardMode.NONE)
        LayerShell.set_exclusive_zone(win, -1)
        LayerShell.set_namespace(win, "umbriel-hold-quit")
        LayerShell.set_anchor(win, LayerShell.Edge.TOP, True)
        LayerShell.set_anchor(win, LayerShell.Edge.LEFT, True)

        self._window = win
        self._current_output = ""
        self._current_margins = (-1, -1)
        self._apply_position(window, output)

        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=9)
        card.add_css_class("hold-quit-card")
        if cancelled:
            card.add_css_class("cancelled")
        card.set_size_request(PILL_WIDTH, PILL_HEIGHT)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        glyph = Gtk.Label(label="×")
        glyph.add_css_class("hold-quit-glyph")
        header.append(glyph)

        title = Gtk.Label(label="Hold to close")
        title.add_css_class("hold-quit-title")
        title.set_xalign(0.0)
        header.append(title)

        app_name = format_app_label(window.app_id, window.title)
        if app_name:
            app_label = Gtk.Label(label=app_name)
            app_label.add_css_class("hold-quit-app")
            app_label.set_hexpand(True)
            app_label.set_xalign(1.0)
            app_label.set_ellipsize(Pango.EllipsizeMode.END)
            header.append(app_label)

        bar = Gtk.ProgressBar()
        bar.add_css_class("hold-quit-bar")
        bar.set_fraction(0.0)

        card.append(header)
        card.append(bar)
        win.set_child(card)
        win.present()

        self._card = card
        self._bar = bar

    def start_hold(
        self,
        window: WindowTarget,
        output: OutputRect | None,
        delay_ms: int,
        start_ns: int,
        on_complete: Callable[[], None],
    ) -> None:
        self._build_window(window, output, cancelled=False)
        gen = self._hold_gen
        duration_ns = max(1, delay_ms) * 1_000_000
        completed = False

        def finish() -> bool:
            nonlocal completed
            self._idle_finish_id = 0
            if completed or gen != self._hold_gen:
                return False
            completed = True
            self._clear_timers()
            if self._bar is not None:
                self._bar.set_fraction(1.0)
            on_complete()
            return False

        def on_tick(_widget: object, _clock: object) -> bool:
            if completed or gen != self._hold_gen or self._bar is None:
                self._tick_id = 0
                return False
            elapsed_ns = time.monotonic_ns() - start_ns
            fraction = max(0.0, min(1.0, elapsed_ns / duration_ns))
            self._bar.set_fraction(fraction)
            if fraction >= 1.0:
                self._tick_id = 0
                if not self._idle_finish_id:
                    self._idle_finish_id = self._GLib.idle_add(finish)
                return False
            return True

        def on_timeout() -> bool:
            self._complete_timer_id = 0
            finish()
            return False

        if self._window is not None:
            self._tick_id = self._window.add_tick_callback(on_tick)
        remaining_ms = max(1, delay_ms - (time.monotonic_ns() - start_ns) // 1_000_000)
        self._complete_timer_id = self._GLib.timeout_add(remaining_ms, on_timeout)

    def reposition(self, window: WindowTarget, output: OutputRect | None) -> None:
        self._apply_position(window, output)

    def show_hint(self, window: WindowTarget, output: OutputRect | None) -> None:
        self._build_window(window, output, cancelled=True)
        self._schedule_hide(HINT_HIDE_MS)

    def cancel_hold(self, *, keep_hint: bool) -> None:
        self._hold_gen += 1
        self._clear_timers()
        if not keep_hint or self._window is None:
            self.hide()
            return
        if self._card is not None:
            self._card.add_css_class("cancelled")
        if self._bar is not None:
            self._bar.set_fraction(0.0)
        self._schedule_hide(HINT_HIDE_MS)

    def _schedule_hide(self, delay_ms: int) -> None:
        gen = self._hold_gen
        if self._hide_timer_id:
            self._GLib.source_remove(self._hide_timer_id)

        def _do_hide() -> bool:
            self._hide_timer_id = 0
            if gen == self._hold_gen:
                self.hide()
            return False

        self._hide_timer_id = self._GLib.timeout_add(delay_ms, _do_hide)

    def hide(self) -> None:
        self._hold_gen += 1
        self._clear_timers()
        if self._window is not None:
            with contextlib.suppress(Exception):
                self._window.destroy()
            self._window = None
            self._card = None
            self._bar = None
            self._current_output = ""
            self._current_margins = (-1, -1)


def init_gtk_app():
    """Return `(Gtk.Application, GLib)` if GTK4 can connect to Wayland, else `(None, GLib)`."""
    Gtk, Gdk, GLib, _Pango, _LayerShell = _load_gtk()
    from gi.repository import Gio

    if not Gtk.init_check() or Gdk.Display.get_default() is None:
        return None, GLib
    return Gtk.Application(flags=Gio.ApplicationFlags.NON_UNIQUE), GLib
