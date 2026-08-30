"""
PCBCoil.py — PCB Coil Geometry Generator
Randall Reynolds
=========================================
Generates trace and via coordinates for multi-layer PCB coils.

All coil classes share a common output format:
    {
        'traces'  : { layer_index (int): {'x': [...], 'y': [...]} },
        'vias'    : { 'x': [...], 'y': [...] },
        'n_layers': int
    }

Classes
-------
RectangularCoil  — chamfered rectangular spiral
CircularCoil     — circular (round) spiral

Shared parameters (both classes)
---------------------------------
center     : (x, y) mm  — board coordinate of the coil centre
sep        : (sx, sy) mm — pitch between adjacent traces.
                           CircularCoil uses only sep[0] (radial pitch);
                           pass a scalar or a 2-tuple.
offset     : (ox, oy) mm — stagger shift applied to every even-numbered
                           layer so adjacent layers interleave.
turns      : int         — number of turns per layer
layers     : int         — number of copper layers to use
spiral_ccw : bool        — True  → counter-clockwise winding (viewed from top)
                           False → clockwise winding

Class-specific parameters
--------------------------
RectangularCoil only:
    width     : outer coil width  in mm
    height    : outer coil height in mm
    chamfer   : corner chamfer distance in mm
    spiral_in : True → spiral starts at outer edge and winds inward (default)
                False → spiral starts at inner edge and winds outward

CircularCoil only:
    diameter     : outer coil diameter in mm
    pts_per_turn : number of line segments per full revolution (resolution)

comments generated with the help of claude
"""

from matplotlib import pyplot as plt
import numpy as np
import math


# ---------------------------------------------------------------------------
#  Helpers
# ---------------------------------------------------------------------------

def _unpack_sep(sep):
    """Accept sep as a scalar or a 2-tuple; always return (sx, sy)."""
    try:
        return float(sep[0]), float(sep[1])
    except TypeError:
        v = float(sep)
        return v, v


def _arc_points(radius, angle_start, angle_end, pts_per_turn, flip):
    """
    Return a list of (x, y) points tracing a circular arc of the given
    radius from angle_start to angle_end, stepping in the winding direction
    (flip=-1 CCW, flip=+1 CW).  The start point is included; the end point
    is included.  The number of intermediate steps is proportional to the
    arc fraction of a full turn.
    """
    # Normalise arc span into the winding direction
    span = (angle_end - angle_start) * flip       # positive = in winding direction
    span = span % (2 * math.pi)                   # keep in [0, 2pi)
    if span == 0:
        return [(radius * math.cos(angle_start),
                 radius * math.sin(angle_start))]

    n_steps = max(1, round(span / (2 * math.pi) * pts_per_turn))
    pts = []
    for k in range(n_steps + 1):
        theta = angle_start + flip * span * k / n_steps
        pts.append((radius * math.cos(theta),
                    radius * math.sin(theta)))
    return pts


# ---------------------------------------------------------------------------
#  Base class
# ---------------------------------------------------------------------------

class PCBCoil:
    """Abstract base — defines the shared output contract."""

    def create(self, *args, **kwargs):
        raise NotImplementedError

    def plot(self, layout, title="PCB Coil"):
        """Quick matplotlib preview of a layout dict."""
        n = layout['n_layers']
        fig, ax = plt.subplots()
        for i in range(n):
            ax.plot(layout['traces'][i]['x'],
                    layout['traces'][i]['y'], '-',
                    label=f"Layer {i}")
        ax.plot(layout['vias']['x'], layout['vias']['y'],
                'ok', markersize=4, label="Vias")
        ax.set_aspect('equal')
        ax.invert_yaxis()
        ax.grid(True)
        ax.legend(fontsize=7, ncol=2)
        ax.set_title(title)
        plt.tight_layout()
        plt.show()


# ---------------------------------------------------------------------------
#  Rectangular coil
# ---------------------------------------------------------------------------

class RectangularCoil(PCBCoil):
    """
    Chamfered rectangular spiral coil.

    Parameters (create)
    -------------------
    center     : (x, y) mm
    width      : outer coil width  in mm
    height     : outer coil height in mm
    chamfer    : corner chamfer distance in mm
    sep        : scalar or (sx, sy) mm — trace pitch
    offset     : (ox, oy) mm — even-layer stagger
    turns      : turns per layer
    layers     : number of copper layers
    spiral_in  : True → outer→inner  (default),  False → inner→outer
    spiral_ccw : True → CCW,  False → CW
    """

    def create(self,
               center     = (0, 0),
               width      = 20.0,
               height     = 20.0,
               chamfer    = 1.0,
               sep        = (1.0, 1.0),
               offset     = (0.5, 0.5),
               turns      = 2,
               layers     = 2,
               spiral_in  = True,
               spiral_ccw = True):

        x0, y0   = float(center[0]), float(center[1])
        w2, h2   = 0.5 * float(width), 0.5 * float(height)
        sx, sy   = _unpack_sep(sep)
        ox, oy   = float(offset[0]), float(offset[1])
        n_turns  = int(turns)
        n_layers = int(layers)

        spiral_dir = -1 if spiral_in  else  1
        spiral_rot =  1 if spiral_ccw else -1

        if spiral_in:
            x_outer, y_outer = w2, h2
            x_inner = w2 - (n_turns - 1) * sx
            y_inner = h2 - (n_turns - 1) * sy
        else:
            x_outer = w2 - (n_turns - 1) * sx
            y_outer = h2 - (n_turns - 1) * sy
            x_inner, y_inner = w2, h2

        spiral = {'x': [], 'y': []}
        for i in range(n_turns):
            lxo  = float(i)     * sx
            lxon = float(i + 1) * sx
            lyo  = float(i)     * sy
            spiral['x'] += [
                 (x_outer + spiral_dir * lxo),
                 (x_outer + spiral_dir * lxo  - chamfer),
                -(x_outer + spiral_dir * lxo  - chamfer),
                -(x_outer + spiral_dir * lxo),
                -(x_outer + spiral_dir * lxo),
                -(x_outer + spiral_dir * lxo  - chamfer),
                 (x_outer + spiral_dir * lxon - chamfer),
                 (x_outer + spiral_dir * lxon),
            ]
            spiral['y'] += [
                -(y_outer + spiral_dir * lyo  - chamfer),
                -(y_outer + spiral_dir * lyo),
                -(y_outer + spiral_dir * lyo),
                -(y_outer + spiral_dir * lyo  - chamfer),
                 (y_outer + spiral_dir * lyo  - chamfer),
                 (y_outer + spiral_dir * lyo),
                 (y_outer + spiral_dir * lyo),
                 (y_outer + spiral_dir * lyo  - chamfer),
            ]

        n_via_outer = math.floor(n_layers / 2) + 1
        n_via_inner = math.floor(n_layers / 2)
        n_via_olen  = (n_via_outer - 1) * 2 * sy
        n_via_ilen  = (n_via_inner - 1) * 2 * sy

        ovias = {'x': [], 'y': []}
        for i in range(n_via_outer):
            ovias['x'].append(x_outer - spiral_dir * 2 * sx)
            ovias['y'].append(spiral_rot * i * sy * 2 - spiral_rot * 0.5 * n_via_olen)

        ivias = {'x': [], 'y': []}
        for i in range(n_via_inner):
            ivias['x'].append(x_inner + spiral_dir * 3 * sx)
            ivias['y'].append(spiral_rot * i * sy * 2 - spiral_rot * 0.5 * n_via_ilen)

        traces = {}
        for i in range(n_layers):
            idx  = i // 2
            tx, ty = [], []

            if (i + 1) % 2 == 1:
                tx += [ovias['x'][idx],
                       ovias['x'][idx] + spiral_dir * sx,
                       ovias['x'][idx] + spiral_dir * 2 * sx]
                ty += [ovias['y'][idx],
                       ovias['y'][idx],
                       ovias['y'][idx] - chamfer]
                tx += spiral['x']
                ty += spiral['y']
                tx += [ivias['x'][idx] - spiral_dir * 2 * sx,
                       ivias['x'][idx] - spiral_dir * sx,
                       ivias['x'][idx]]
                ty += [ivias['y'][idx] + chamfer,
                       ivias['y'][idx],
                       ivias['y'][idx]]
            else:
                tx += [ivias['x'][idx] + ox,
                       ivias['x'][idx] - spiral_dir * sx + ox,
                       ivias['x'][idx] - spiral_dir * 2 * sx + ox]
                ty += [ivias['y'][idx],
                       ivias['y'][idx],
                       ivias['y'][idx] - chamfer]
                tx += [x + ox for x in spiral['x'][::-1]]
                ty += [-y + oy for y in spiral['y'][::-1]]
                tx += [ovias['x'][idx + 1] + spiral_dir * 2 * sx + ox,
                       ovias['x'][idx + 1] + spiral_dir * sx + ox,
                       ovias['x'][idx + 1]]
                ty += [ovias['y'][idx + 1] + chamfer,
                       ovias['y'][idx + 1],
                       ovias['y'][idx + 1]]

            traces[i] = {'x': tx, 'y': ty}

        vias = {
            'x': ovias['x'] + ivias['x'],
            'y': ovias['y'] + ivias['y'],
        }

        if not spiral_ccw:
            for i in range(n_layers):
                traces[i]['x'] = traces[i]['x'][::-1]
                traces[i]['y'] = [-y for y in traces[i]['y'][::-1]]
            vias['y'] = [-y for y in vias['y']]

        for i in range(n_layers):
            traces[i]['x'] = [x + x0 for x in traces[i]['x']]
            traces[i]['y'] = [y + y0 for y in traces[i]['y']]
        vias['x'] = [x + x0 for x in vias['x']]
        vias['y'] = [y + y0 for y in vias['y']]

        return {'traces': traces, 'vias': vias, 'n_layers': n_layers}


# ---------------------------------------------------------------------------
#  Circular coil
# ---------------------------------------------------------------------------

class CircularCoil(PCBCoil):
    """
    Circular (round) spiral coil with fully smooth lead-in and lead-out arcs.

    Via placement and arc smoothness
    ---------------------------------
    Every lead-in and lead-out is a short arc that arrives at the spiral
    tangentially — no kinks anywhere.

    Outer vias sit on the approach circle (r + sx).  They are placed just
    *behind* 0° in the winding direction, so the lead-in arc travels a short
    distance *with* the winding to arrive at (r+sx, 0°), then a single radial
    step drops to spiral[0] = (r, 0°).  Arc and spiral are both tangential at
    0° so the join is straight.

    Inner vias sit on the last-turn circle (r_inner_end).  They are placed
    just *ahead* of last_angle in the winding direction.  The lead-out arc
    continues the spiral a short way to reach the via, so the via IS the arc
    endpoint — no radial step, no kink.

    Parameters (create)
    -------------------
    center       : (x, y) mm
    diameter     : outer coil diameter in mm
    sep          : scalar or (sx, sy) mm — radial pitch (only sx used)
    offset       : (ox, oy) mm — even-layer stagger
    turns        : turns per layer
    layers       : number of copper layers
    pts_per_turn : line segments per full revolution (angular resolution)
    spiral_ccw   : True → CCW,  False → CW
    """

    def create(self,
               center       = (0, 0),
               diameter     = 20.0,
               sep          = (1.0, 1.0),
               offset       = (0.5, 0.5),
               turns        = 2,
               layers       = 2,
               pts_per_turn = 100,
               spiral_in  = True,
               spiral_ccw = True):

        # ── unpack ──────────────────────────────────────────
        x0, y0   = float(center[0]), float(center[1])
        r        = float(diameter) * 0.5
        sx, sy   = _unpack_sep(sep)
        ox       = abs(float(offset[0]))
        oy       = abs(float(offset[1]))
        n_turns  = int(turns)
        n_layers = int(layers)
        # flip convention (KiCad y-down screen):
        #   CCW on screen → angles decrease in maths → flip = -1
        #   CW  on screen → angles increase in maths → flip = +1
        flip   = -1 if spiral_ccw else 1
        dtheta = 2 * math.pi / pts_per_turn

        # ── via ring radii ───────────────────────────────────
        r_outer_via = r + 2*sx                    # approach circle, one step outside
        r_inner_end = r - (n_turns - 1) * sx   # last-turn radius
        r_inner_via = r_inner_end - 2*sx          # inner vias sit ON the last-turn circle

        if r_inner_via <= 0:
            raise ValueError(
                f"Last-turn radius={r_inner_via:.3f} mm ≤ 0. "
                f"Reduce turns ({n_turns}), sep ({sx}), or increase diameter ({diameter})."
            )

        # ── spiral body ──────────────────────────────────────
        # Starts at (r, 0°), winds inward by sx each turn.
        spiral_x, spiral_y = [], []
        for i in range(n_turns):
            r_turn = r - float(i) * sx
            for j in range(pts_per_turn):
                spiral_x.append(r_turn * math.cos(j * dtheta))
                spiral_y.append(r_turn * math.sin(j * dtheta * flip))

        # ── via locations ────────────────────────────────────
        # Both rings built with n_via_outer entries so even-layer [idx+1]
        # access is always in range. n_via_inner entries of the exit ring
        # are written as board vias.
        # Vias are centred on y=0 using symmetric angular spacing.
        n_via_outer = math.floor(n_layers / 2) + 1
        n_via_inner = math.floor(n_layers / 2)

        otheta = math.asin(2 * sx / r_outer_via)
        # outer_ring_as_entry: n_via_outer entries with n_via_outer spacing (spiral_in=True)
        outer_ring = {'x': [], 'y': []}
        for i in range(n_via_outer):
            outer_ring['x'].append(r_outer_via * math.cos(otheta * (i - (n_via_outer-1)/2)))
            outer_ring['y'].append(r_outer_via * math.sin(otheta * (i - (n_via_outer-1)/2)))
        # outer_ring_as_exit: n_via_inner entries with n_via_inner spacing (spiral_in=False)
        # Padded with one extra so even-layer [idx+1] indexing never goes out of range.
        outer_ring_as_exit = {'x': [], 'y': []}
        for i in range(n_via_inner):
            outer_ring_as_exit['x'].append(r_outer_via * math.cos(otheta * (i - (n_via_inner-1)/2)))
            outer_ring_as_exit['y'].append(r_outer_via * math.sin(otheta * (i - (n_via_inner-1)/2)))
        outer_ring_as_exit['x'].append(outer_ring_as_exit['x'][-1])
        outer_ring_as_exit['y'].append(outer_ring_as_exit['y'][-1])

        itheta = math.asin(2 * sx / r_inner_via)
        # inner_ring has n_via_outer entries for trace indexing, but the positions
        # depend on which role it plays:
        #   spiral_in=True:  exit ring  — n_via_inner board vias, spaced as n_via_inner
        #   spiral_in=False: entry ring — n_via_outer board vias, spaced as n_via_outer
        # We build two sets of positions and pick at assignment time.
        inner_ring_as_exit = {'x': [], 'y': []}   # n_via_inner spacing, padded to n_via_outer
        for i in range(n_via_inner):
            inner_ring_as_exit['x'].append(r_inner_via * math.cos(itheta * (i - (n_via_inner-1)/2)))
            inner_ring_as_exit['y'].append(r_inner_via * math.sin(itheta * (i - (n_via_inner-1)/2)))
        # pad with last entry so [idx+1] indexing never goes out of range
        inner_ring_as_exit['x'].append(inner_ring_as_exit['x'][-1])
        inner_ring_as_exit['y'].append(inner_ring_as_exit['y'][-1])

        inner_ring_as_entry = {'x': [], 'y': []}  # n_via_outer spacing
        for i in range(n_via_outer):
            inner_ring_as_entry['x'].append(r_inner_via * math.cos(itheta * (i - (n_via_outer-1)/2)))
            inner_ring_as_entry['y'].append(r_inner_via * math.sin(itheta * (i - (n_via_outer-1)/2)))

        # ── spiral body (always computed inward) ─────────────
        spiral = {'x': [], 'y': []}
        for i in range(n_turns):
            r_turn = r - float(i) * sx
            theta_start = math.asin((outer_ring['y'][0] - oy) / r_outer_via) if i == 0           else -2*math.pi/180
            theta_stop  = math.asin((inner_ring_as_exit['y'][n_via_inner-1] + oy) / r_inner_via) if i == n_turns - 1 else  2*math.pi/180
            theta_start = theta_start % (2 * math.pi)
            for angle in np.arange(theta_start, theta_stop, -2*math.pi/180):
                spiral['x'].append( r_turn * math.cos(angle * flip))
                spiral['y'].append(-r_turn * math.sin(angle * flip))

        # ── spiral_in / spiral_out ────────────────────────────
        # spiral_in=True  : outer ring = entry (right side), inner = exit (left side)
        #                   lead step goes inward  (-ox from entry, +ox from exit)
        # spiral_in=False : reverse spiral, inner ring = entry, outer = exit
        #                   lead step goes outward (+ox from entry, -ox from exit)
        if spiral_in:
            entry_ring = outer_ring          # 3 outer vias, n_via_outer spacing
            exit_ring  = inner_ring_as_exit  # 2 inner vias, n_via_inner spacing (padded)
            o_sign = -1
        else:
            spiral['x'] = spiral['x'][::-1]
            spiral['y'] = spiral['y'][::-1]
            entry_ring = inner_ring_as_entry  # 3 inner vias, n_via_outer spacing
            exit_ring  = outer_ring_as_exit   # 2 outer vias, n_via_inner spacing
            o_sign = +1

        # ── calculate traces for each layer ──────────────────
        # Odd  layers: entry_ring[idx]   → spiral → exit_ring[idx]
        # Even layers: exit_ring[idx]    → reversed spiral (+stagger) → entry_ring[idx+1]
        traces = {}
        for i in range(n_layers):
            idx  = i // 2
            tx, ty = [], []
            if (i + 1) % 2 == 1:
                tx += [entry_ring['x'][idx], entry_ring['x'][idx] + o_sign * ox]
                tx += spiral['x']
                tx += [exit_ring['x'][idx] - o_sign * ox, exit_ring['x'][idx]]
                ty += [entry_ring['y'][idx], entry_ring['y'][idx]]
                ty += spiral['y']
                ty += [exit_ring['y'][idx], exit_ring['y'][idx]]
            else:
                tx += [exit_ring['x'][idx], exit_ring['x'][idx] - o_sign * ox]
                tx += [x + ox for x in spiral['x'][::-1]]
                tx += [entry_ring['x'][idx+1] + o_sign * ox, entry_ring['x'][idx+1]]
                ty += [exit_ring['y'][idx], exit_ring['y'][idx]]
                ty += [-y + oy for y in spiral['y'][::-1]]
                ty += [entry_ring['y'][idx+1], entry_ring['y'][idx+1]]

            traces[i] = {'x': tx, 'y': ty}

        # Board vias: entry ring (n_via_outer entries) + exit ring (n_via_inner entries)
        vias = {'x': entry_ring['x'][:n_via_outer] + exit_ring['x'][:n_via_inner],
                'y': entry_ring['y'][:n_via_outer] + exit_ring['y'][:n_via_inner]}
        
        if not spiral_ccw:
            for i in range(n_layers):
                traces[i]['x'] = traces[i]['x'][::-1]
                traces[i]['y'] = [-y for y in traces[i]['y'][::-1]]
            vias['y'] = [-y for y in vias['y']]

        for i in range(n_layers):
            traces[i]['x'] = [x + x0 for x in traces[i]['x']]
            traces[i]['y'] = [y + y0 for y in traces[i]['y']]
        vias['x'] = [x + x0 for x in vias['x']]
        vias['y'] = [y + y0 for y in vias['y']]

        return {'traces': traces, 'vias': vias, 'n_layers': n_layers}


# ---------------------------------------------------------------------------
#  Quick-test / preview
# ---------------------------------------------------------------------------

if __name__ == '__main__':

    rect = RectangularCoil()
    rect_layout = rect.create(
        center     = (100, 100),
        width      = 20.0,
        height     = 20.0,
        chamfer    = 1.0,
        sep        = (1.0, 1.0),
        offset     = (0.5, 0.5),
        turns      = 3,
        layers     = 4,
        spiral_in  = True,
        spiral_ccw = True,
    )
    #rect.plot(rect_layout, title="Rectangular Coil")

    circ = CircularCoil()
    circ_layout = circ.create(
        center       = (0, 0),
        diameter     = 40.0,
        sep          = (1.0, 1.0),
        offset       = (0.5, 0.5),
        turns        = 4,
        layers       = 4,
        pts_per_turn = 72,
        spiral_ccw   = True,
    )
    circ.plot(circ_layout, title="Circular Coil")s