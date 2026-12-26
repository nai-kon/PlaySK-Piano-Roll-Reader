import platform
import threading
import time

import numpy as np
import wx

from color import Color
from controls import BasePanel
from roll_scroll import FPScounter


class VacuumChart(BasePanel):
    """Vacuum chart"""

    def __init__(self, parent, pos: tuple[int, int]=(0, 0), caption: str="") -> None:
        BasePanel.__init__(self, parent, wx.ID_ANY, pos=pos)
        caption = wx.StaticText(self, wx.ID_ANY, caption)
        scale: float = parent.get_dpiscale_factor()
        size = parent.get_dipscaled_size(wx.Size(200, 140))
        self.gauge = OscilloGraph(self, scale, size)

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(caption)
        sizer.Add(self.gauge)
        self.SetSizer(sizer)
        self.Fit()

    @property
    def vacuum(self):
        return self.gauge.val

    @vacuum.setter
    def vacuum(self, val: float):
        self.gauge.val = val

    def destroy(self):
        self.gauge.on_destroy(None)
        self.Destroy()


class OscilloGraph(BasePanel):
    def __init__(self, parent, scale: float, size: wx.Size, max_vacuum=50) -> None:
        BasePanel.__init__(self, parent, wx.ID_ANY, size=size)
        self.scale = scale
        self.w, self.h = size.GetWidth(), size.GetHeight()
        self.max_vacuum = max_vacuum
        self.plot_scale = self.h / self.max_vacuum

        self.val = 0.0
        self.xs = np.arange(self.w, step=self.scale).astype(np.intc)
        self.ys = np.full(self.xs.size, self.h - 1, dtype=np.intc)
        self.plots = np.dstack((self.xs, self.ys))

        self.graph_color = Color.vacuum_gauge_graph()
        self.grid = wx.Bitmap(self.w, self.h)
        grid_scale = self.scale if platform.system() == "Windows" else self.scale * self.GetDPIScaleFactor()
        self.grid.CreateWithDIPSize(size, grid_scale)
        self.init_grid()
        self.SetDoubleBuffered(True)
        self.count = FPScounter("vacuum")

        self.Bind(wx.EVT_WINDOW_DESTROY, self.on_destroy)
        self.Bind(wx.EVT_PAINT, self.on_paint)

        self.fps = 65

        self.thread_enable = True
        self.thread_lock = threading.Lock()
        self.thread_worker = threading.Thread(target=self.load_thread)
        self.thread_worker.start()

    def on_destroy(self, event) -> None:
        self.thread_enable = False
        if self.thread_worker.is_alive():
            self.thread_worker.join(timeout=3)

    def init_grid(self) -> None:
        dc = wx.BufferedDC(wx.ClientDC(self), self.grid)
        dc = wx.GCDC(dc)  # for anti-aliasing

        dc.SetBackground(wx.Brush(Color.vacuum_gauge_bg()))
        dc.Clear()

        # grid line
        dc.SetPen(wx.Pen(Color.vacuum_gauge_grid(), int(1 * self.scale), wx.SOLID))
        dc.DrawLineList([(x, 0, x, self.h - 1) for x in range(0, self.w, int(50 * self.scale))])
        dc.DrawLineList([(0, int(y * self.plot_scale), self.w - 1, int(y * self.plot_scale)) for y in range(0, self.max_vacuum, 10)])

        # scale
        scale = 1 if platform.system() == "Windows" else self.scale
        font_size = int(12 * scale)
        dc.SetFont(wx.Font(font_size, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        dc.SetTextForeground(Color.vacuum_gauge_scale())
        extent = dc.GetTextExtent("0")
        dc.DrawTextList(["40", "30", "20", "10"], [(2, int(v * self.plot_scale - extent.height // 2)) for v in (10, 20, 30, 40)])

    def load_thread(self) -> None:
        while self.thread_enable:
            t1 = time.perf_counter()
            self.ys[0:-1] = self.ys[1:]
            self.ys[-1] = np.array(self.h - self.val * self.plot_scale - 1, dtype=np.intc)

            if self.thread_lock.acquire(timeout=0):
                self.plots = np.dstack((self.xs, self.ys))
                self.thread_lock.release()
                wx.CallAfter(self.refresh_after_update)

            elapsed_time = time.perf_counter() - t1
            sleep_time = (1 / self.fps) - elapsed_time
            if sleep_time > 0:
                time.sleep(sleep_time)
            self.count()
        print("end OscilloGraph.load_thread")

    def refresh_after_update(self) -> None:
        if self.thread_enable:
            self.Refresh(False)

    def on_paint(self, event) -> None:
        dc = wx.PaintDC(self)
        dc.DrawBitmap(self.grid, 0, 0)
        dc = wx.GCDC(dc)  # for anti-aliasing
        dc.SetPen(wx.Pen(self.graph_color, int(2 * self.scale), wx.SOLID))
        with self.thread_lock:
            dc.DrawLinesFromBuffer(self.plots)


if __name__ == "__main__":
    pf = platform.system()
    if pf == "Windows":
        from ctypes import windll
        windll.winmm.timeBeginPeriod(1)
        windll.shcore.SetProcessDpiAwareness(True)

    app = wx.App()
    frame = wx.Frame(None, wx.ID_ANY, "vacuum gauge")
    panel1 = VacuumChart(frame, (0, 0), "Treble Vacuum")
    panel2 = VacuumChart(frame, (0, 0), "Treble Vacuum")

    def slider_value_change(event):
        obj = event.GetEventObject()
        panel1.vacuum = obj.GetValue()
        panel2.vacuum = obj.GetValue() + 10

    slider = wx.Slider(frame, value=0, minValue=0, maxValue=40, size=frame.get_dipscaled_size(wx.Size(200, 100)), style=wx.SL_LABELS)
    slider.Bind(wx.EVT_SLIDER, slider_value_change)

    sizer = wx.BoxSizer(wx.VERTICAL)
    sizer.Add(panel1)
    sizer.Add(panel2)
    sizer.Add(slider)
    frame.SetSizer(sizer)
    frame.Fit()

    frame.Show()
    app.MainLoop()

    if pf == "Windows":
        from ctypes import windll
        windll.winmm.timeEndPeriod(1)
