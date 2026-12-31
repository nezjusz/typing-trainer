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
.result { font-size: 84px; font-weight: 800; }
.letter { font-family: monospace; font-size: 20px; font-weight: 700; padding: 6px 14px;
          border-radius: 10px; background: alpha(@error_color, 0.18); color: @error_color; }
@keyframes record { 50% { transform: scale(1.12); color: #f6d32d; } }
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
        self.practice = False
        self.timer = 0

        self.lang_button = self._menu("language", "Language (F2)",
                                      [(name, name) for name in sorted(WORDS)])
        self.time_button = self._menu("duration", "Duration (F3)",
                                      [(duration_label(d), d) for d in DURATIONS])
        restart = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text="Restart (Tab)",
                             focusable=False)
        restart.connect("clicked", lambda _b: self.restart())
        self.practice_action = Gio.SimpleAction.new_stateful(
            "practice", None, GLib.Variant("b", False))
        self.practice_action.connect("change-state", self.set_practice)
        self.add_action(self.practice_action)
        practice = Gtk.ToggleButton(label="Weak Letters", action_name="win.practice",
                                    tooltip_text="Practice the letters you miss most (F4)",
                                    focusable=False)
        header = Adw.HeaderBar()
        header.pack_start(self.lang_button)
        header.pack_start(self.time_button)
        header.pack_end(restart)
        header.pack_end(practice)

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
        test = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)
        for child in (stats, self.time_bar, self.text, self.message):
            test.append(child)
        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE,
                               transition_duration=350, margin_top=16, margin_bottom=16,
                               margin_start=32, margin_end=32)
        self.stack.add_named(test, "test")
        self.stack.add_named(self._results_page(), "results")
        view = Adw.ToolbarView(content=self.stack)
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

    def _results_page(self):
        self.result_title = Gtk.Label(css_classes=["title-2"])
        self.result_wpm = Gtk.Label(css_classes=["result", "numeric"])
        self.result_details = Gtk.Label(css_classes=["dim-label"], justify=Gtk.Justification.CENTER)
        self.letters_title = Gtk.Label(css_classes=["heading"])
        self.letters_box = Gtk.Box(spacing=8, halign=Gtk.Align.CENTER)
        again = Gtk.Button(label="Try Again", tooltip_text="Tab or Enter", focusable=False,
                           css_classes=["pill", "suggested-action"])
        again.connect("clicked", lambda _b: self.restart())
        self.practice_now = Gtk.Button(label="Practice Weak Letters", focusable=False,
                                       tooltip_text="F4", css_classes=["pill"])
        self.practice_now.connect("clicked", lambda _b: self.start_practice())
        buttons = Gtk.Box(spacing=12, halign=Gtk.Align.CENTER, margin_top=12)
        buttons.append(again)
        buttons.append(self.practice_now)

        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10,
                       valign=Gtk.Align.CENTER)
        for child in (self.result_title, self.result_wpm, self.result_details,
                      self.letters_title, self.letters_box, buttons):
            page.append(child)
        self.count_up = Adw.TimedAnimation.new(
            page, 0, 1, 900, Adw.CallbackAnimationTarget.new(
                lambda value, *_: self.result_wpm.set_label(f"{round(value)} WPM")))
        self.count_up.set_easing(Adw.Easing.EASE_OUT_CUBIC)
        return page

    def set_practice(self, action, state):
        action.set_state(state)
        self.practice = state.get_boolean()
        self.restart()

    def start_practice(self):
        self.practice_action.change_state(GLib.Variant("b", True))

    def restart(self):
        self.stop_timer()
        self.stack.set_visible_child_name("test")
        weak = self.scores.weak_letters(self.language) if self.practice else {}
        self.session = Session(self.language, self.duration, weak=weak)
        self.lang_button.set_label(self.language)
        self.time_button.set_label(duration_label(self.duration))
        best = max(self.scores.matching(self.language, self.duration), default=None)
        self.values["Best"].set_label("–" if best is None else str(best))
        if weak:
            self.message.set_label("Practicing: " + "  ".join(weak))
        elif self.practice:
            self.message.set_label("No missed letters yet, so these are normal words")
        else:
            self.message.set_label("Start typing when you are ready")
        self.text.show(self.session, new_test=True)
        self.time_bar.follow(self.session)
        self.update_stats()

    def show_results(self):
        s = self.session
        best = max(self.scores.matching(self.language, self.duration), default=0)
        record = self.scores.add(self.language, self.duration, s.wpm, s.accuracy,
                                 s.letters, self.practice)
        if self.practice:
            title, compare = "Practice done", "Practice does not change your best score"
        elif record:
            title = "New best!"
            compare = f"Previous best: {best} WPM" if best else "Your first score here"
        else:
            title, compare = "Time's up!", f"Best: {best} WPM"
        self.result_title.set_label(title)
        self.result_details.set_label(
            f"{s.accuracy}% accuracy  ·  {s.hits} correct keys  ·  {s.keys - s.hits} mistakes\n"
            f"{self.language}, {duration_label(self.duration)}  ·  {compare}")

        while child := self.letters_box.get_first_child():
            self.letters_box.remove(child)
        missed = [(char, n) for char, n in s.missed.most_common(8) if n]
        for char, n in missed:
            self.letters_box.append(Gtk.Label(label=f"{char} ×{n}", css_classes=["letter"]))
        self.letters_title.set_label("Letters you missed" if missed else "No missed letters!")
        self.practice_now.set_visible(bool(self.scores.weak_letters(self.language)))

        self.result_wpm.remove_css_class("record")
        self.stack.set_visible_child_name("results")
        self.count_up.pause()
        self.count_up.set_value_to(s.wpm)
        self.count_up.reset()
        self.count_up.play()
        if record:
            self.result_wpm.add_css_class("record")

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
        self.show_results()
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
        elif keyval == Gdk.KEY_F4:
            if self.session.finished:
                self.start_practice()
            else:
                self.practice_action.activate(None)
        elif keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            if self.session.finished:
                self.restart()
        elif keyval == Gdk.KEY_BackSpace:
            self.session.backspace(word=ctrl)
            self.text.show(self.session)
        else:
            return False
        return True

    def on_text(self, _context, text):
        if self.session.finished:
            return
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
