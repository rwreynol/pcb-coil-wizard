"""
CoilGeneratorPlugin.py — KiCad Action Plugin
Randall Reynolds

Generates multi-layer rectangular and circular coils using PCBCoil.py.

Place this file alongside PCBCoil.py in your KiCad scripting/plugins folder.

Comments generated with the help of claude
"""

import pcbnew
import math
import wx
import PCBCoil

import os, sys
sys.path.insert(0, os.path.dirname(__file__))


# ─────────────────────────────────────────────────────────────────────────────
#  Helpers
# ─────────────────────────────────────────────────────────────────────────────

class NumCtrl(wx.TextCtrl):
    """Text control that always returns a validated number."""
    def __init__(self, parent, value="0", allow_float=True, **kw):
        super().__init__(parent, value=str(value), **kw)
        self._float = allow_float

    def GetValue(self):
        raw = super().GetValue().strip()
        try:
            return float(raw) if self._float else int(raw)
        except ValueError:
            return 0.0 if self._float else 0


def _place_rect_coil(board, layout, layers, trace_w_mm):
    """Write a RectangularCoil layout to the board."""
    width_iu = pcbnew.FromMM(trace_w_mm)
    for l_idx, layer in enumerate(layers):
        trace = layout['traces'][l_idx]
        xs, ys = trace['x'], trace['y']
        for i in range(len(xs) - 1):
            track = pcbnew.PCB_TRACK(board)
            track.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(xs[i]),
                                           pcbnew.FromMM(ys[i])))
            track.SetEnd(  pcbnew.VECTOR2I(pcbnew.FromMM(xs[i+1]),
                                           pcbnew.FromMM(ys[i+1])))
            track.SetWidth(width_iu)
            track.SetLayer(layer)
            board.Add(track)

    vx, vy = layout['vias']['x'], layout['vias']['y']
    for x, y in zip(vx, vy):
        via = pcbnew.PCB_VIA(board)
        via.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
        via.SetWidth(pcbnew.FromMM(0.6))
        via.SetDrill(pcbnew.FromMM(0.3))
        via.SetLayerPair(layers[0], layers[-1])
        board.Add(via)


def _place_circ_coil(board, layout, layers, trace_w_mm):
    """Write a CircularCoil layout to the board."""
    _place_rect_coil(board, layout, layers, trace_w_mm)   # same structure


# ─────────────────────────────────────────────────────────────────────────────
#  Dialog
# ─────────────────────────────────────────────────────────────────────────────

class CoilGeneratorDialog(wx.Dialog):

    ACCENT   = wx.Colour(0, 188, 212)
    BG_DARK  = wx.Colour(18, 22, 30)
    BG_PANEL = wx.Colour(26, 32, 44)
    BG_CARD  = wx.Colour(34, 42, 58)
    FG_TEXT  = wx.Colour(220, 230, 245)
    FG_DIM   = wx.Colour(120, 140, 170)
    FG_GREEN = wx.Colour(72, 199, 142)
    FG_RED   = wx.Colour(255, 100, 100)

    def __init__(self, parent):
        super().__init__(
            parent,
            title="⬡  Coil Generator",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
            size=(640, 760),
        )
        self.SetBackgroundColour(self.BG_DARK)
        self._build_ui()
        self.CenterOnParent()

    # ── UI construction ───────────────────────────────────────────────────────

    def _build_ui(self):
        root = wx.BoxSizer(wx.VERTICAL)

        # Header
        header = wx.Panel(self)
        header.SetBackgroundColour(self.BG_PANEL)
        h_sizer = wx.BoxSizer(wx.HORIZONTAL)
        title = wx.StaticText(header, label="COIL GENERATOR")
        title.SetFont(wx.Font(16, wx.FONTFAMILY_DEFAULT,
                              wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        title.SetForegroundColour(self.ACCENT)
        sub = wx.StaticText(header, label="KiCad PCB Coil Tool")
        sub.SetForegroundColour(self.FG_DIM)
        vt = wx.BoxSizer(wx.VERTICAL)
        vt.Add(title, 0)
        vt.Add(sub, 0, wx.TOP, 2)
        h_sizer.Add(vt, 1, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 14)
        header.SetSizer(h_sizer)
        root.Add(header, 0, wx.EXPAND)

        accent_line = wx.Panel(self, size=(-1, 2))
        accent_line.SetBackgroundColour(self.ACCENT)
        root.Add(accent_line, 0, wx.EXPAND)

        # Shared parameters
        shared = self._make_card(self, "  Common Parameters")
        grid = wx.FlexGridSizer(cols=4, vgap=8, hgap=12)
        grid.AddGrowableCol(1); grid.AddGrowableCol(3)
        self.center_x = self._field(shared, grid, "Center X (mm):", "100")
        self.center_y = self._field(shared, grid, "Center Y (mm):", "100")
        self.trace_w  = self._field(shared, grid, "Trace Width (mm):", "0.25")
        self.spacing  = self._field(shared, grid, "Spacing (mm):", "0.5")
        self.turns    = self._field(shared, grid, "Turns:", "12", allow_float=False)
        self.chamfer  = self._field(shared, grid, "Chamfer (mm):", "1.0")
        shared.GetSizer().Add(grid, 0, wx.EXPAND | wx.ALL, 10)
        root.Add(shared, 0, wx.EXPAND | wx.ALL, 10)

        # Notebook
        self.nb = wx.Notebook(self)
        self.nb.SetBackgroundColour(self.BG_CARD)
        self._build_rect_tab()
        self._build_circ_tab()
        root.Add(self.nb, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        # Status
        self.status = wx.StaticText(self, label="  Ready")
        self.status.SetForegroundColour(self.FG_DIM)
        self.status.SetBackgroundColour(self.BG_PANEL)
        root.Add(self.status, 0, wx.EXPAND)

        # Buttons
        btn_row = wx.BoxSizer(wx.HORIZONTAL)
        btn_row.AddStretchSpacer()
        self.btn_preview  = self._make_btn(self, "Preview",      self.BG_CARD)
        self.btn_generate = self._make_btn(self, "Generate Coil", self.ACCENT,
                                           fg=self.BG_DARK, bold=True)
        self.btn_close    = self._make_btn(self, "Close",         self.BG_PANEL)
        btn_row.Add(self.btn_preview,  0, wx.RIGHT, 6)
        btn_row.Add(self.btn_generate, 0, wx.RIGHT, 6)
        btn_row.Add(self.btn_close,    0, wx.RIGHT, 10)
        root.Add(btn_row, 0, wx.TOP | wx.BOTTOM, 10)
        self.SetSizer(root)

        self.btn_generate.Bind(wx.EVT_BUTTON, self.on_generate)
        self.btn_preview.Bind(wx.EVT_BUTTON,  self.on_preview)
        self.btn_close.Bind(wx.EVT_BUTTON,    lambda e: self.Close())

    def _build_rect_tab(self):
        page = wx.Panel(self.nb)
        page.SetBackgroundColour(self.BG_CARD)
        sizer = wx.BoxSizer(wx.VERTICAL)

        desc = wx.StaticText(page,
            label="Chamfered rectangular spiral. Each adjacent layer is staggered\n"
                  "by half the pitch for tighter inter-layer coupling.")
        desc.SetForegroundColour(self.FG_DIM)
        sizer.Add(desc, 0, wx.ALL, 12)

        grid = wx.FlexGridSizer(cols=4, vgap=8, hgap=12)
        grid.AddGrowableCol(1); grid.AddGrowableCol(3)
        self.rect_w = self._field(page, grid, "Outer Width (mm):",  "49")
        self.rect_h = self._field(page, grid, "Outer Height (mm):", "49")

        # spiral_in toggle
        self.rect_spiral_in = wx.CheckBox(page, label="Spiral inward (outer → inner)")
        self.rect_spiral_in.SetValue(True)
        self.rect_spiral_in.SetForegroundColour(self.FG_TEXT)
        self.rect_spiral_in.SetBackgroundColour(self.BG_CARD)
        grid.Add(self.rect_spiral_in, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 4)
        grid.AddSpacer(0)

        # spiral_ccw toggle
        self.rect_spiral_ccw = wx.CheckBox(page, label="Counter-clockwise winding")
        self.rect_spiral_ccw.SetValue(True)
        self.rect_spiral_ccw.SetForegroundColour(self.FG_TEXT)
        self.rect_spiral_ccw.SetBackgroundColour(self.BG_CARD)
        grid.Add(self.rect_spiral_ccw, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 4)
        grid.AddSpacer(0)

        sizer.Add(grid, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 12)
        page.SetSizer(sizer)
        self.nb.AddPage(page, "  Rectangular  ")

    def _build_circ_tab(self):
        page = wx.Panel(self.nb)
        page.SetBackgroundColour(self.BG_CARD)
        sizer = wx.BoxSizer(wx.VERTICAL)

        desc = wx.StaticText(page,
            label="Circular spiral coil. Smooth arc lead-in and lead-out\n"
                  "connect each layer to its vias without sharp angles.")
        desc.SetForegroundColour(self.FG_DIM)
        sizer.Add(desc, 0, wx.ALL, 12)

        grid = wx.FlexGridSizer(cols=4, vgap=8, hgap=12)
        grid.AddGrowableCol(1); grid.AddGrowableCol(3)
        self.circ_diam = self._field(page, grid, "Outer Diameter (mm):", "49")
        self.circ_pts  = self._field(page, grid, "Segments / turn:",     "72",
                                     allow_float=False)

        self.circ_spiral_ccw = wx.CheckBox(page, label="Counter-clockwise winding")
        self.circ_spiral_ccw.SetValue(True)
        self.circ_spiral_ccw.SetForegroundColour(self.FG_TEXT)
        self.circ_spiral_ccw.SetBackgroundColour(self.BG_CARD)
        grid.Add(self.circ_spiral_ccw, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 4)
        grid.AddSpacer(0)

        sizer.Add(grid, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 12)
        page.SetSizer(sizer)
        self.nb.AddPage(page, "  Circular  ")

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _make_card(self, parent, title):
        card = wx.Panel(parent)
        card.SetBackgroundColour(self.BG_CARD)
        sizer = wx.BoxSizer(wx.VERTICAL)
        lbl = wx.StaticText(card, label=title)
        lbl.SetFont(wx.Font(9, wx.FONTFAMILY_DEFAULT,
                            wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        lbl.SetForegroundColour(self.ACCENT)
        lbl.SetBackgroundColour(self.BG_CARD)
        sizer.Add(lbl, 0, wx.LEFT | wx.TOP, 10)
        sep = wx.Panel(card, size=(-1, 1))
        sep.SetBackgroundColour(wx.Colour(60, 75, 100))
        sizer.Add(sep, 0, wx.EXPAND | wx.TOP | wx.LEFT | wx.RIGHT, 6)
        card.SetSizer(sizer)
        return card

    def _field(self, parent, grid, label, default, allow_float=True):
        lbl = wx.StaticText(parent, label=label)
        lbl.SetForegroundColour(self.FG_TEXT)
        lbl.SetBackgroundColour(self.BG_CARD)
        ctrl = NumCtrl(parent, value=default, allow_float=allow_float,
                       size=(110, -1), style=wx.TE_RIGHT)
        ctrl.SetBackgroundColour(wx.Colour(40, 50, 68))
        ctrl.SetForegroundColour(self.FG_TEXT)
        grid.Add(lbl,  0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 4)
        grid.Add(ctrl, 0, wx.EXPAND)
        return ctrl

    def _make_btn(self, parent, label, bg, fg=None, bold=False):
        btn = wx.Button(parent, label=label, size=(130, 34))
        btn.SetBackgroundColour(bg)
        btn.SetForegroundColour(fg or self.FG_TEXT)
        if bold:
            f = btn.GetFont(); f.SetWeight(wx.FONTWEIGHT_BOLD); btn.SetFont(f)
        return btn

    def _set_status(self, msg, colour=None):
        self.status.SetLabel("  " + msg)
        self.status.SetForegroundColour(colour or self.FG_DIM)
        self.status.Refresh()

    def _common(self):
        return dict(
            center_x = self.center_x.GetValue(),
            center_y = self.center_y.GetValue(),
            trace_w  = self.trace_w.GetValue(),
            spacing  = self.spacing.GetValue(),
            turns    = self.turns.GetValue(),
            chamfer  = self.chamfer.GetValue(),
        )

    # ── Events ────────────────────────────────────────────────────────────────

    def on_preview(self, event):
        tab  = self.nb.GetSelection()
        p    = self._common()
        name = ["Rectangular", "Circular"][tab]
        lines = [
            f"Type       : {name}",
            f"Center     : ({p['center_x']:.2f}, {p['center_y']:.2f}) mm",
            f"Trace width: {p['trace_w']:.3f} mm",
            f"Spacing    : {p['spacing']:.3f} mm",
            f"Turns      : {int(p['turns'])}",
            f"Chamfer    : {p['chamfer']:.2f} mm",
        ]
        if tab == 0:
            lines += [
                f"Outer W×H  : {self.rect_w.GetValue():.1f} × {self.rect_h.GetValue():.1f} mm",
                f"Spiral in  : {self.rect_spiral_in.GetValue()}",
                f"CCW        : {self.rect_spiral_ccw.GetValue()}",
            ]
        else:
            lines += [
                f"Diameter   : {self.circ_diam.GetValue():.1f} mm",
                f"Seg/turn   : {int(self.circ_pts.GetValue())}",
                f"CCW        : {self.circ_spiral_ccw.GetValue()}",
            ]
        wx.MessageBox("\n".join(lines), "Parameter Preview",
                      wx.OK | wx.ICON_INFORMATION, self)

    def on_generate(self, event):
        try:
            tab = self.nb.GetSelection()
            if tab == 0:
                self._gen_rectangular()
            else:
                self._gen_circular()
            self._set_status("✓  Coil generated successfully!", self.FG_GREEN)
            pcbnew.Refresh()
        except Exception as ex:
            self._set_status(f"✗  {ex}", self.FG_RED)
            wx.MessageBox(str(ex), "Generation Error", wx.OK | wx.ICON_ERROR, self)

    # ── Generators ────────────────────────────────────────────────────────────

    def _gen_rectangular(self):
        p        = self._common()
        board    = pcbnew.GetBoard()
        layers   = list(board.GetEnabledLayers().CuStack())
        spacing  = p['spacing']

        coil   = PCBCoil.RectangularCoil()
        layout = coil.create(
            center     = (p['center_x'], p['center_y']),
            width      = self.rect_w.GetValue(),
            height     = self.rect_h.GetValue(),
            chamfer    = p['chamfer'],
            sep        = (spacing, spacing),
            offset     = (0.5 * spacing, 0.5 * spacing),
            turns      = int(p['turns']),
            layers     = len(layers),
            spiral_in  = self.rect_spiral_in.GetValue(),
            spiral_ccw = self.rect_spiral_ccw.GetValue(),
        )
        _place_rect_coil(board, layout, layers, p['trace_w'])

    def _gen_circular(self):
        p        = self._common()
        board    = pcbnew.GetBoard()
        layers   = list(board.GetEnabledLayers().CuStack())
        spacing  = p['spacing']

        coil   = PCBCoil.CircularCoil()
        layout = coil.create(
            center       = (p['center_x'], p['center_y']),
            diameter     = self.circ_diam.GetValue(),
            sep          = (spacing, spacing),
            offset       = (0.5 * spacing, 0.5 * spacing),
            turns        = int(p['turns']),
            layers       = len(layers),
            pts_per_turn = int(self.circ_pts.GetValue()),
            spiral_ccw   = self.circ_spiral_ccw.GetValue(),
        )
        _place_circ_coil(board, layout, layers, p['trace_w'])


# ─────────────────────────────────────────────────────────────────────────────
#  KiCad Action Plugin
# ─────────────────────────────────────────────────────────────────────────────

class CoilGeneratorPlugin(pcbnew.ActionPlugin):

    def defaults(self):
        self.name               = "Multi-Layer Coil Generator EMSG"
        self.category           = "Coil Tools"
        self.description        = "Generates multi-layer rectangular and circular coils"
        self.show_toolbar_button = True
        #self.icon_file_name = os.path.join(os.path.dirname(__file__), '..', 'resources', 'icon.png')

    def Run(self):
        app    = wx.GetApp() or wx.App(False)
        parent = wx.FindWindowByName("PcbFrame") or None
        dlg    = CoilGeneratorDialog(parent)
        dlg.ShowModal()
        dlg.Destroy()


CoilGeneratorPlugin().register()