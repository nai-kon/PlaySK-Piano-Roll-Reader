import math
import platform
import time

import wx

from controls import BasePanel


class VacuumMeter(BasePanel):
    """A 0-40 vacuum dial with the same constructor and value API as VacuumGauge."""

    def __init__(self, parent, pos: tuple[int, int] = (0, 0), caption: str = "") -> None:
        BasePanel.__init__(self, parent, wx.ID_ANY, pos=pos)

        scale: float = parent.get_dpiscale_factor()
        size = parent.get_dipscaled_size(wx.Size(200, 140))
        self.dial = VacuumDial(self, scale, size)
        self.meter = self.dial

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(self.dial, 0, wx.ALIGN_CENTER)
        if caption:
            sizer.Add(wx.StaticText(self, wx.ID_ANY, caption), 0, wx.ALIGN_CENTER)
        self.SetSizer(sizer)
        self.Fit()

    @property
    def vacuum(self) -> float:
        return self.dial.val

    @vacuum.setter
    def vacuum(self, value: float) -> None:
        self.dial.val = value

    def destroy(self) -> None:
        self.dial.on_destroy(None)


class VacuumDial(BasePanel):
    def __init__(self, parent, scale: float, size: wx.Size, max_vacuum: float = 40.0) -> None:
        BasePanel.__init__(self, parent, wx.ID_ANY, size=size)
        self.scale = scale
        self.w, self.h = size.GetWidth(), size.GetHeight()
        self.max_vacuum = max_vacuum
        self.val = 0.0
        self._val = 0.0
        self._target = 0.0
        self._velocity = 0.0
        self._last_update = time.perf_counter()
        self._animation_timer = wx.Timer(self)
        self.grid = wx.Bitmap(self.w, self.h)
        self.init_grid()
        self.SetDoubleBuffered(True)
        self.Bind(wx.EVT_PAINT, self.on_paint)
        self.Bind(wx.EVT_TIMER, self.on_timer)
        self.Bind(wx.EVT_WINDOW_DESTROY, self.on_destroy)
        self._animation_timer.Start(16)

    @property
    def val(self) -> float:
        return self._val

    @val.setter
    def val(self, value: float) -> None:
        self._target = value

    def on_destroy(self, event) -> None:
        if self._animation_timer.IsRunning():
            self._animation_timer.Stop()

    def on_timer(self, event) -> None:
        now = time.perf_counter()
        dt = min(now - self._last_update, 0.05)
        self._last_update = now

        if dt <= 0:
            return

        # Damped spring. An under-damped response gives a brief overshoot
        # when the vacuum changes rapidly, while the target is still reached.
        stiffness = 150.0
        damping = 15.0
        displacement = self._target - self._val
        acceleration = stiffness * displacement - damping * self._velocity
        self._velocity += acceleration * dt
        self._val += self._velocity * dt

        if abs(displacement) < 0.01 and abs(self._velocity) < 0.01:
            self._val = self._target
            self._velocity = 0.0

        wx.CallAfter(self.Refresh, False)


    def point(self, radius: float, angle_deg: float) -> tuple[float, float]:
        angle = math.radians(angle_deg)
        cx = self.w / 2
        cy = self.h * 0.85
        return cx + radius * math.cos(angle), cy - radius * math.sin(angle)


    def init_grid(self) -> None:
        dc = wx.BufferedDC(wx.ClientDC(self), self.grid)
        dc = wx.GCDC(dc)  # for anti-aliasing

        dc.SetBackground(wx.Brush("#222222"))
        dc.Clear()

        cx = self.w / 2
        cy = self.h * 0.85
        outer_r = self.w * 0.47
        rim_r = outer_r
        face_r = outer_r * 0.88

        dc.SetPen(wx.Pen("#111111", max(1, int(2 * self.scale)), wx.SOLID))
        dc.SetBrush(wx.Brush("#111111"))
        dc.DrawCircle(int(cx), int(cy), int(rim_r))

        dc.SetPen(wx.Pen("#777777", max(1, int(1 * self.scale)), wx.SOLID))
        dc.SetBrush(wx.Brush("#f1f0e8"))
        dc.DrawCircle(int(cx), int(cy), int(face_r))

        major_pen = wx.Pen("#262626", max(1, int(2 * self.scale)), wx.SOLID)
        minor_pen = wx.Pen("#262626", max(1, int(1 * self.scale)), wx.SOLID)

        for value in range(0, 41):
            angle = 180 - 180 * (value / self.max_vacuum)
            major = value % 5 == 0
            dc.SetPen(major_pen if major else minor_pen)
            inner_r = face_r * (0.80 if major else 0.86)
            outer_r_tick = face_r * 0.94
            x1, y1 = self.point(inner_r, angle)
            x2, y2 = self.point(outer_r_tick, angle)
            dc.DrawLine(int(x1), int(y1), int(x2), int(y2))

        font_size = int(11 * self.scale)
        dc.SetFont(wx.Font(font_size, wx.FONTFAMILY_SWISS, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        dc.SetTextForeground("#2b2b28")
        for value in range(0, 41, 5):
            angle = 180 - 180 * (value / self.max_vacuum)
            radius = face_r * 0.66
            x, y = self.point(radius, angle)
            text = str(value)
            extent = dc.GetTextExtent(text)
            dc.DrawText(text, int(x - extent.width / 2), int(y - extent.height / 2))

    def on_paint(self, event) -> None:
        dc = wx.PaintDC(self)
        dc.DrawBitmap(self.grid, 0, 0)
        dc = wx.GCDC(dc)

        cx = self.w / 2
        cy = self.h * 0.85
        outer_r = self.w * 0.47
        face_r = outer_r * 0.88


        # Permit a small distance outside the 0/40 scale for visual overshoot.
        needle_value = max(-2.0, min(self.max_vacuum + 2.0, self.val))
        needle_angle = 180 - 180 * (needle_value / self.max_vacuum)
        needle_length = face_r * 0.85
        nx, ny = self.point(needle_length, needle_angle)
        dc.SetPen(wx.Pen("#242424", max(1, int(3 * self.scale)), wx.SOLID))

        tail_angle = needle_angle + 180
        tail_length = face_r * 0.18
        tx, ty = self.point(tail_length, tail_angle)
        dc.DrawLine(int(tx), int(ty), int(nx), int(ny))

        hub_r = face_r * 0.09
        dc.SetPen(wx.Pen("#555555", max(1, int(1 * self.scale)), wx.SOLID))
        dc.SetBrush(wx.Brush("#202020"))
        dc.DrawCircle(int(cx), int(cy), int(hub_r))
        dc.SetBrush(wx.Brush("#8a8a86"))
        dc.DrawCircle(int(cx - hub_r * 0.25), int(cy - hub_r * 0.25), max(1, int(hub_r * 0.22)))


# Compatibility with the existing module/class naming.
VacuumGauge = VacuumMeter
OscilloMeter = VacuumDial
OscilloGraph = VacuumDial


if __name__ == "__main__":
    pf = platform.system()
    if pf == "Windows":
        from ctypes import windll
        windll.winmm.timeBeginPeriod(1)
        windll.shcore.SetProcessDpiAwareness(True)

    app = wx.App()
    frame = wx.Frame(None, wx.ID_ANY, "vacuum meter")
    panel1 = VacuumMeter(frame, (0, 0), "Bass Vacuum")
    panel2 = VacuumMeter(frame, (0, 0), "Treble Vacuum")

    def slider_value_change(event):
        panel1.vacuum = event.GetInt()
        panel2.vacuum = event.GetInt()

    slider = wx.Slider(frame, value=0, minValue=0, maxValue=40,
                       size=frame.GetFromDIP(wx.Size(200, 100)),
                       style=wx.SL_LABELS)
    slider.Bind(wx.EVT_SLIDER, slider_value_change)

    sizer = wx.BoxSizer(wx.HORIZONTAL)
    sizer.Add(panel1, 0, wx.ALL, 5)
    sizer.Add(panel2, 0, wx.ALL, 5)
    sizer.Add(slider, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
    frame.SetSizer(sizer)
    frame.Fit()

    frame.Show()
    app.MainLoop()

    if pf == "Windows":
        from ctypes import windll
        windll.winmm.timeEndPeriod(1)
