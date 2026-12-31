#!/usr/bin/env python3
"""Typing trainer (GTK 4 / libadwaita). Fully usable from the keyboard."""
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk

from engine import Scores, Session
from lineview import LineView, TimeBar
from words import WORDS

SCORES_FILE = Path(__file__).resolve().parent / "scores.json"
DURATIONS = [10, 15, 30, 45, 60, 90, 120, 180, 300, 600]
DEFAULT_LANGUAGE, DEFAULT_DURATION = "English", 30
CSS = """
.typing { font-family: monospace; font-size: 26px; }
.stat { font-size: 30px; font-weight: 800; }
@keyframes record { 50% { transform: scale(1.35); color: #f6d32d; } }
.record { animation: record 600ms ease-in-out 2; }
"""


def duration_label(seconds):
    return f"{seconds} s" if seconds < 120 else f"{seconds // 60} min"


class Window(Adw.ApplicationWindow):
    def __init__(self, app, scores_file=SCORES_FILE):
        super().__init__(application=app, title="Typing Trainer",
                         default_width=820, default_height=460)
        self.scores = Scores(scores_file)
        self.language, self.duration = DEFAULT_LANGUAGE, DEFAULT_DURATION
        self.timer = 0

        self.lang_button = self._menu("language", "Language (F2)",
                                      [(name, name) for name in sorted(WORDS)])
        self.time_button = self._menu("duration", "Duration (F3)",
                                      [(duration_label(d), d) for d in DURATIONS])
        restart = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text="Restart (Tab)",
                             focusable=False)
        restart.connect("clicked", lambda _b: self.restart())
        header = Adw.HeaderBar()
        header.pack_start(self.lang_button)
        header.pack_start(self.time_button)
        header.pack_end(restart)

        stats = Gtk.Box(spacing=48, halign=Gtk.Align.CENTER)
        self.values = {}
        for name in ("Time", "WPM", "Accuracy", "Best"):
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            value = Gtk.Label(css_classes=["stat", "numeric"], width_chars=5)
            box.append(value)
            box.append(Gtk.Label(label=name, css_classes=["dim-label"]))
            stats.append(box)
            self.values[name] = value

        self.time_bar = TimeBar()
        self.text = LineView()
        self.message = Gtk.Label(wrap=True, css_classes=["title-4"])
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20, margin_top=16,
                          margin_bottom=16, margin_start=32, margin_end=32)
        for child in (stats, self.time_bar, self.text, self.message):
            content.append(child)
        self.toasts = Adw.ToastOverlay(child=content)
        self.toast = None
        view = Adw.ToolbarView(content=self.toasts)
        view.add_top_bar(header)
        self.set_content(view)

        # The input context turns key presses into text, including dead keys
        # and Compose sequences (for example ~ followed by n gives ñ).
        self.im = Gtk.IMContextSimple()
        self.im.connect("commit", self.on_text)
        self.keys = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        self.keys.set_im_context(self.im)
        self.keys.connect("key-pressed", self.on_key)
        self.add_controller(self.keys)
        self.connect("close-request", self.on_close)
        self.restart()

    def _menu(self, name, tooltip, choices):
        """Dropdown whose choice is stored in the attribute called `name`."""
        values = {str(value): value for _label, value in choices}
        action = Gio.SimpleAction.new_stateful(
            name, GLib.VariantType("s"), GLib.Variant("s", str(getattr(self, name))))

        def chosen(action, state):
            action.set_state(state)
            setattr(self, name, values[state.get_string()])
            self.restart()

        action.connect("change-state", chosen)
        self.add_action(action)
        menu = Gio.Menu()
        for label, value in choices:
            item = Gio.MenuItem.new(label, None)
            item.set_action_and_target_value(f"win.{name}", GLib.Variant("s", str(value)))
            menu.append_item(item)
        button = Gtk.MenuButton(menu_model=menu, tooltip_text=tooltip,
                                always_show_arrow=True, focus_on_click=False)
        button.get_popover().connect("notify::visible", self.on_menu_visible)
        return button

    def menu_open(self):
        return any(b.get_popover().get_visible() for b in (self.lang_button, self.time_button))

    def on_menu_visible(self, *_):
        # While a menu is open, the keyboard belongs to it.
        self.keys.set_im_context(None if self.menu_open() else self.im)
        if not self.menu_open():
            # GTK focuses the button as the menu closes, so clear it afterwards.
            GLib.idle_add(self.set_focus, None)

    def stop_timer(self):
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0

    def restart(self):
        self.stop_timer()
        self.session = Session(self.language, self.duration)
        self.lang_button.set_label(self.language)
        self.time_button.set_label(duration_label(self.duration))
        best = max(self.scores.matching(self.language, self.duration), default=None)
        self.values["Best"].set_label("–" if best is None else str(best))
        self.message.set_label("Start typing when you are ready")
        if self.toast:
            self.toast.dismiss()
            self.toast = None
        self.values["Best"].remove_css_class("record")
        self.text.show(self.session, new_test=True)
        self.time_bar.follow(self.session)
        self.update_stats()

    def update_stats(self):
        s = self.session
        self.values["Time"].set_label(str(int(s.remaining + 0.999)))
        self.values["WPM"].set_label(str(s.wpm))
        self.values["Accuracy"].set_label(f"{s.accuracy}%")

    def tick(self):
        self.update_stats()
        if not self.session.finished:
            return GLib.SOURCE_CONTINUE
        self.timer = 0
        s = self.session
        record = self.scores.add(self.language, self.duration, s.wpm, s.accuracy)
        best = max(self.scores.matching(self.language, self.duration))
        self.values["Best"].set_label(str(best))
        # Stays until closed with its X button or until the next test.
        self.toast = Adw.Toast(
            title=("New best! " if record else "Time! ")
            + f"{s.wpm} WPM, {s.accuracy}% accuracy. Press Tab to go again.",
            timeout=0)
        self.toasts.add_toast(self.toast)
        if record:
            self.values["Best"].add_css_class("record")
        return GLib.SOURCE_REMOVE

    def on_key(self, _controller, keyval, _code, state):
        if self.menu_open():
            return False
        ctrl = bool(state & Gdk.ModifierType.CONTROL_MASK)
        if keyval in (Gdk.KEY_Tab, Gdk.KEY_ISO_Left_Tab):
            if state & Gdk.ModifierType.ALT_MASK:
                return False
            self.restart()
        elif keyval == Gdk.KEY_F2:
            self.lang_button.popup()
        elif keyval == Gdk.KEY_F3:
            self.time_button.popup()
        elif keyval == Gdk.KEY_BackSpace:
            self.session.backspace(word=ctrl)
            self.text.show(self.session)
        elif keyval not in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            return False
        return True

    def on_text(self, _context, text):
        for char in text:
            if not char.isprintable():
                continue
            misses = self.session.keys - self.session.hits
            self.session.type(char)
            if self.session.keys - self.session.hits > misses:
                self.text.mistake()
        if self.session.started is not None and not self.session.finished and not self.timer:
            self.timer = GLib.timeout_add(200, self.tick)
            self.time_bar.follow(self.session)
            self.message.set_label("")
        self.text.show(self.session)

    def on_close(self, _window):
        self.stop_timer()
        return False


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id="local.typingtrainer",
                         flags=Gio.ApplicationFlags.DEFAULT_FLAGS)

    def do_activate(self):
        if window := self.get_active_window():
            window.present()
            return
        css = Gtk.CssProvider()
        css.load_from_string(CSS)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        quit_action = Gio.SimpleAction(name="quit")
        quit_action.connect("activate", lambda *_: self.quit())
        self.add_action(quit_action)
        self.set_accels_for_action("app.quit", ["<Control>q"])
        Window(self).present()


if __name__ == "__main__":
    App().run()
