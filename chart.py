"""Line chart of typing speed, one point per test."""
import math

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("Gsk", "4.0")
gi.require_version("Graphene", "1.0")
from gi.repository import Adw, Gdk, GObject, Graphene, Gsk, Gtk

# (light, dark) pairs that stay distinct for colour-blind readers.
SERIES = {False: ("#257de0", "#338ced"), True: ("#f47230", "#e76624")}
SURFACE = ("#fafafb", "#222226")
LEFT, RIGHT, TOP, BOTTOM = 40, 40, 24, 24


def color(pair):
    rgba = Gdk.RGBA()
    rgba.parse(pair[Adw.StyleManager.get_default().get_dark()])
    return rgba


def nice_ticks(low, high):
    """Round axis values that cover low..high with 3 to 6 lines."""
    for step in (5, 10, 20, 50, 100, 200):
        first, last = math.floor(low / step) * step, math.ceil(high / step) * step
        if last - first < 2 * step:
            last = first + 2 * step
        if (last - first) / step <= 5:
            break
    return list(range(first, last + 1, step))


def circle(x, y, radius):
    builder = Gsk.PathBuilder()
    builder.add_circle(Graphene.Point().init(x, y), radius)
    return builder.to_path()


class LegendMark(Gtk.Widget):
    def __init__(self, practice):
        super().__init__(width_request=12, height_request=12, valign=Gtk.Align.CENTER)
        self.practice = practice

    def do_snapshot(self, snapshot):
        draw_marker(snapshot, self.get_width() / 2, self.get_height() / 2, self.practice, 4)


def draw_marker(snapshot, x, y, practice, radius):
    """Normal tests are filled dots; practice tests are hollow rings."""
    fill = Gsk.FillRule.WINDING
    snapshot.append_fill(circle(x, y, radius + 2), fill, color(SURFACE))
    if practice:
        snapshot.append_stroke(circle(x, y, radius), Gsk.Stroke.new(2), color(SERIES[True]))
    else:
        snapshot.append_fill(circle(x, y, radius + 0.5), fill, color(SERIES[False]))


class ProgressChart(Gtk.Widget):
    __gsignals__ = {"selected": (GObject.SignalFlags.RUN_FIRST, None, (int,))}

    def __init__(self):
        super().__init__(vexpand=True, hexpand=True, height_request=170, css_classes=["chart"])
        self.items, self.selected, self.reveal = [], -1, 1.0
        self.animation = Adw.TimedAnimation.new(
            self, 0, 1, 700, Adw.CallbackAnimationTarget.new(self._set_reveal))
        motion = Gtk.EventControllerMotion()
        motion.connect("motion", self._hover)
        self.add_controller(motion)

    def _set_reveal(self, value, *_):
        self.reveal = value
        self.queue_draw()

    def show(self, items):
        self.items = items
        self.select(len(items) - 1)
        self.animation.reset()
        self.animation.play()

    def select(self, index):
        self.selected = max(0, min(index, len(self.items) - 1)) if self.items else -1
        self.emit("selected", self.selected)
        self.queue_draw()

    def _x(self, index):
        width = self.get_width() - LEFT - RIGHT
        if len(self.items) == 1:
            return LEFT + width / 2
        return LEFT + width * index / (len(self.items) - 1)

    def _hover(self, _controller, x, _y):
        if self.items:
            nearest = min(range(len(self.items)), key=lambda i: abs(self._x(i) - x))
            if nearest != self.selected:
                self.select(nearest)

    def _text(self, snapshot, text, x, y, align=0.5, alpha=0.65):
        """Draw text; align 0 starts at x, 0.5 centres on x, 1 ends at x."""
        layout = self.create_pango_layout(text)
        width, height = layout.get_pixel_size()
        ink = self.get_color()
        ink.alpha *= alpha
        x = max(0, min(x - width * align, self.get_width() - width))
        snapshot.save()
        snapshot.translate(Graphene.Point().init(x, y - height / 2))
        snapshot.append_layout(layout, ink)
        snapshot.restore()

    def do_snapshot(self, snapshot):
        if not self.items:
            return
        width, height = self.get_width(), self.get_height()
        speeds = [s["wpm"] for s in self.items]
        ticks = nice_ticks(min(speeds), max(speeds))
        plot = height - TOP - BOTTOM

        def y_of(wpm):
            return TOP + plot * (1 - (wpm - ticks[0]) / (ticks[-1] - ticks[0]))

        hairline = self.get_color()
        hairline.alpha *= 0.12
        for tick in ticks:
            y = round(y_of(tick))
            snapshot.append_color(
                hairline, Graphene.Rect().init(LEFT, y, width - LEFT - RIGHT, 1))
            self._text(snapshot, str(tick), LEFT - 12, y, align=1)
        dates = [s["date"][:10] for s in self.items]
        if dates[0] == dates[-1]:
            self._text(snapshot, dates[0], width / 2, height - 8)
        else:
            self._text(snapshot, dates[0], LEFT, height - 8, align=0)
            self._text(snapshot, dates[-1], width - RIGHT, height - 8, align=1)

        points = [(self._x(i), y_of(s["wpm"]), bool(s.get("practice")))
                  for i, s in enumerate(self.items)]
        x, y, _practice = points[self.selected]
        guide = self.get_color()
        guide.alpha *= 0.35
        snapshot.append_color(guide, Graphene.Rect().init(x - 0.5, TOP, 1, plot))

        snapshot.push_clip(Graphene.Rect().init(0, 0, width * self.reveal, height))
        for practice in (True, False):
            series = [p for p in points if p[2] == practice]
            if len(series) > 1:
                builder = Gsk.PathBuilder()
                builder.move_to(*series[0][:2])
                for px, py, _p in series[1:]:
                    builder.line_to(px, py)
                stroke = Gsk.Stroke.new(2)
                stroke.set_line_join(Gsk.LineJoin.ROUND)
                snapshot.append_stroke(builder.to_path(), stroke, color(SERIES[practice]))
        for i, (px, py, practice) in enumerate(points):
            draw_marker(snapshot, px, py, practice, 6 if i == self.selected else 4)
        self._text(snapshot, str(speeds[self.selected]), x, y - 17, alpha=1)
        snapshot.pop()
