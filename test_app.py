"""Open the real window, type a line and finish a test. Needs a display."""
import sys
import tempfile
import traceback
from pathlib import Path

import main
from main import App, Gio, GLib, Window

passed = False


def check(window):
    first, following = window.session.target, window.session.next_target
    window.on_text(None, first)
    assert window.session.target == following
    window.activate_action("win.language", GLib.Variant("s", "Polski"))
    assert (window.language, window.session.typed) == ("Polski", "")
    window.on_text(None, window.session.target[:10])
    window.session.started -= window.duration
    window.stop_timer()
    window.tick()
    assert window.stack.get_visible_child_name() == "results"
    assert len(window.scores.items) == 1
    window.on_text(None, "stray keys")
    assert len(window.session.typed) == 10

    window.restart()
    assert window.stack.get_visible_child_name() == "test"
    window.on_text(None, "#")
    missed = window.session.target[0]
    window.session.started -= window.duration
    window.stop_timer()
    window.tick()
    window.start_practice()
    assert window.practice and list(window.session.weak) == [missed]
    window.activate_action("win.practice", None)
    assert not window.practice and not window.session.weak


def run(app, window):
    global passed
    try:
        check(window)
        passed = True
    except Exception:
        traceback.print_exc()
    app.quit()
    return GLib.SOURCE_REMOVE


class TestApp(App):
    def do_activate(self):
        App.do_activate(self)
        GLib.timeout_add(500, run, self, self.get_active_window())


with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
    # Never touch the player's real scores.
    main.Window = lambda app: Window(app, Path(folder) / "scores.json")
    app = TestApp()
    app.set_flags(Gio.ApplicationFlags.NON_UNIQUE)
    app.run()

print("OK" if passed else "FAILED")
sys.exit(not passed)
