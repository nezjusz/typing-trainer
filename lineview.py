"""Animated view of the current line and the next one."""
import math

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("Graphene", "1.0")
gi.require_version("Gsk", "4.0")
from gi.repository import Adw, Gdk, GLib, Graphene, Gsk, Gtk

from engine import LINE_CHARS

NEXT_SCALE = 0.8
MAX_ZOOM = 1.8  # how far the text may grow in a large window
NEXT_ALPHA = 0.45


def rgba(text):
    color = Gdk.RGBA()
    color.parse(text)
    return color


CARET = rgba("#3584e4")


def markup(target, typed):
    out = []
    for i, char in enumerate(target):
        text = GLib.markup_escape_text(char)
        if i >= len(typed):
            out.append(text)
        elif typed[i] == char:
            out.append(f'<span foreground="#2ec27e">{text}</span>')
        elif char == " ":
            out.append(f'<span background="#e01b24">{text}</span>')
        else:
            out.append(f'<span foreground="#e01b24" underline="single">{text}</span>')
    return "".join(out)


class LineView(Gtk.Widget):
    def __init__(self):
        super().__init__(vexpand=True, css_classes=["typing"], overflow=Gtk.Overflow.HIDDEN)
        self.current = self.next = self.previous = ""
        self.line_number = 0
        self.caret = self.slide = self.shake = 0.0
        self.caret_goal = 0
        # Adwaita skips these when the user turns animations off in GNOME.
        self.caret_anim = self._animation("caret", 110)
        self.slide_anim = self._animation("slide", 320)
        self.shake_anim = self._animation("shake", 260)
        self.slide = self.shake = 1.0

    def _animation(self, name, duration):
        def changed(value, *_):
            setattr(self, name, value)
            self.queue_draw()
        animation = Adw.TimedAnimation.new(
            self, 0, 1, duration, Adw.CallbackAnimationTarget.new(changed))
        animation.set_easing(Adw.Easing.EASE_OUT_CUBIC)
        return animation

    @staticmethod
    def _play(animation, start=0.0, end=1.0):
        animation.pause()
        animation.set_value_from(start)
        animation.set_value_to(end)
        animation.reset()
        animation.play()

    def show(self, session, new_test=False):
        if new_test or session.line_number != self.line_number:
            self.previous = "" if new_test else self.current
            self.line_number = session.line_number
            self._play(self.slide_anim)
        self.current = markup(session.target, session.typed)
        self.next = markup(session.next_target, "")
        if len(session.typed) != self.caret_goal:
            self.caret_goal = len(session.typed)
            self._play(self.caret_anim, self.caret, self.caret_goal)
        self.queue_draw()

    def mistake(self):
        self._play(self.shake_anim)

    def _char_size(self):
        width, height = self.create_pango_layout("0" * 20).get_pixel_size()
        return width / 20, height

    def do_measure(self, orientation, _for_size):
        width, height = self._char_size()
        size = width * (LINE_CHARS + 1) if orientation == Gtk.Orientation.HORIZONTAL else height * 4
        return math.ceil(size), math.ceil(size), -1, -1

    def _draw_line(self, snapshot, text, x, y, scale, alpha):
        if not text or alpha <= 0:
            return
        layout = self.create_pango_layout("")
        layout.set_markup(text, -1)
        snapshot.save()
        snapshot.translate(Graphene.Point().init(x, y))
        snapshot.scale(scale, scale)
        snapshot.push_opacity(alpha)
        snapshot.append_layout(layout, self.get_color())
        snapshot.pop()
        snapshot.restore()

    def do_snapshot(self, snapshot):
        char, height = self._char_size()
        zoom = max(1, min(self.get_width() / (char * (LINE_CHARS + 1)),
                          self.get_height() / (height * 4), MAX_ZOOM))
        snapshot.scale(zoom, zoom)
        gap = height * 1.7
        x = (self.get_width() / zoom - char * LINE_CHARS) / 2
        top = (self.get_height() / zoom - gap - height) / 2
        p = self.slide
        wobble = math.sin(self.shake * math.pi * 4) * 5 * (1 - self.shake)

        self._draw_line(snapshot, self.previous, x, top - p * height, 1, 1 - p)
        y = top + (1 - p) * gap
        scale = NEXT_SCALE + (1 - NEXT_SCALE) * p
        self._draw_line(snapshot, self.current, x + wobble, y, scale,
                        NEXT_ALPHA + (1 - NEXT_ALPHA) * p)
        self._draw_line(snapshot, self.next, x, top + gap + (1 - p) * height * 0.6,
                        NEXT_SCALE, NEXT_ALPHA * p)

        bar = Graphene.Rect().init(x + wobble + self.caret * char * scale - 2, y, 3, height * scale)
        rounded = Gsk.RoundedRect()
        rounded.init_from_rect(bar, 1.5)
        snapshot.push_rounded_clip(rounded)
        snapshot.append_color(CARET, bar)
        snapshot.pop()


class TimeBar(Gtk.Widget):
    """Thin bar redrawn on every frame, with sub-pixel movement."""

    def __init__(self):
        super().__init__(height_request=4, hexpand=True)
        self.session = None
        self.shown = 1.0
        self.tick_id = 0

    def follow(self, session):
        self.session = session
        if not self.tick_id:
            self.tick_id = self.add_tick_callback(self._tick)

    def _tick(self, *_):
        s = self.session
        if s.started is None:
            # Waiting for the first key: glide back to full, then go idle.
            self.shown += (1 - self.shown) * 0.2
            idle = self.shown > 0.999
            if idle:
                self.shown = 1.0
        else:
            self.shown = s.remaining / s.duration
            idle = s.finished
        self.queue_draw()
        if idle:
            self.tick_id = 0
            return GLib.SOURCE_REMOVE
        return GLib.SOURCE_CONTINUE

    def do_snapshot(self, snapshot):
        width, height = self.get_width(), self.get_height()
        trough = self.get_color()
        trough.alpha *= 0.15
        accent = Adw.StyleManager.get_default().get_accent_color_rgba()
        for length, color in ((width, trough), (width * self.shown, accent)):
            if length <= 0:
                continue
            rect = Graphene.Rect().init(0, 0, length, height)
            rounded = Gsk.RoundedRect()
            rounded.init_from_rect(rect, min(height, length) / 2)
            snapshot.push_rounded_clip(rounded)
            snapshot.append_color(color, rect)
            snapshot.pop()
