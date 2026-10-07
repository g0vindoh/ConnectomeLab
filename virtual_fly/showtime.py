"""Show features for the live window (presentation only -- nothing here changes a simulation or a result).

  BrainSound   : the brain made audible. Every spike of the replayed run becomes a click (a busy brain crackles, a
                 silenced one goes quiet); every spike of the output neuron adds a clear "ping" -- the decision you hear.
  signal_route : the strongest active chain from the sensory neurons to the output neuron in a run, traced backwards
                 from the output through excitatory synapses of neurons that fired earlier (synapses x spike count).
  draw_route   : that chain drawn on the brain picture, each link lighting up when its neuron actually fired; links
                 whose neuron stays silent in the run on screen are drawn broken (only possible after an attack).
  PRESENTER    : the scripted tours for presenter mode, with their captions.
"""
import numpy as np
from PIL import Image, ImageDraw

# ------------------------------------------------------------------------------------------------ sound
class BrainSound:
    def __init__(self):
        self.ok = False; self.on = True
        try:
            import pygame
            if not pygame.mixer.get_init(): pygame.mixer.init(22050, -16, 2, 512)
            self.rate, _, self.nch = pygame.mixer.get_init(); self.pg = pygame
            pygame.mixer.set_num_channels(16); self.ch = pygame.mixer.Channel(15); self.ok = True
        except Exception:
            return
        r = self.rate
        t = np.arange(int(0.004 * r)) / r                                   # a 4 ms click: a fast-decaying tick
        self.click = (np.sin(2 * np.pi * 2400 * t) * np.exp(-t / 0.0008)).astype(np.float32)
        t = np.arange(int(0.06 * r)) / r                                    # a 60 ms ping for the output neuron
        self.ping = (0.6 * np.sin(2 * np.pi * 1320 * t) * np.exp(-t / 0.018)).astype(np.float32)
        self.rng = np.random.default_rng(0)

    def frame(self, n_spikes, out_spikes, dur_s):
        """Queue `dur_s` seconds of audio: n_spikes clicks scattered in time (capped), plus a ping per output spike."""
        if not (self.ok and self.on) or (n_spikes <= 0 and out_spikes <= 0): return
        n = int(self.rate * dur_s) + len(self.ping); buf = np.zeros(n, np.float32)
        k = int(min(n_spikes, 220)); L = len(self.click)
        if k:
            amp = 0.9 / np.sqrt(max(k, 1)) + 0.05
            for p in self.rng.integers(0, max(n - L, 1), k): buf[p:p + L] += amp * self.click * self.rng.uniform(0.6, 1.0)
        for j in range(int(min(out_spikes, 4))):
            p = int(j * (n - len(self.ping)) / max(out_spikes, 1)); buf[p:p + len(self.ping)] += self.ping
        pcm = (np.clip(buf, -1, 1) * 32000).astype(np.int16)
        if self.nch == 2: pcm = np.repeat(pcm[:, None], 2, axis=1)
        snd = self.pg.sndarray.make_sound(np.ascontiguousarray(pcm))
        if not self.ch.get_busy(): self.ch.play(snd)
        elif self.ch.get_queue() is None: self.ch.queue(snd)


# ------------------------------------------------------------------------------------------------ signal route
_CSC = {}


def signal_route(brain, stim, readouts, spike_t, spike_i, branch=(3, 2, 2, 1)):
    """Edges (pre, post) of the strongest active chain from the stimulus to the readout(s), and each neuron's first
    spike time (ms) in this run. Score of a link = synapses(pre -> post, excitatory) x spikes(pre), with pre firing
    before post. Built backwards from the readout; a branch stops when it reaches a stimulus neuron."""
    key = id(brain)
    if key not in _CSC: _CSC.clear(); _CSC[key] = brain.W.tocsc()
    W = _CSC[key]; N = brain.N
    spike_t = np.asarray(spike_t); spike_i = np.asarray(spike_i)
    cnt = np.bincount(spike_i, minlength=N) if spike_i.size else np.zeros(N, int)
    first = np.full(N, np.inf);
    if spike_i.size: np.minimum.at(first, spike_i, spike_t)
    stim = set(int(s) for s in stim); edges, seen = [], set()
    layer = [int(r) for r in readouts if cnt[int(r)] > 0]
    for depth, k in enumerate(branch):
        nxt = []
        for post in layer:
            if post in stim: continue
            col = W.getcol(post); pre = col.indices; w = col.data
            ok = (w > 0) & (cnt[pre] > 0) & (first[pre] < first[post])
            if not ok.any(): continue
            pre, sc = pre[ok], w[ok] * cnt[pre[ok]]
            order = np.argsort(-sc); picks = [int(p) for p in pre[order[:k]]]
            s_pre = [int(p) for p in pre[order] if int(p) in stim]           # always connect to the input if it is there
            if s_pre and s_pre[0] not in picks and depth >= 1: picks[-1] = s_pre[0]
            for p in picks:
                if (p, post) not in seen: seen.add((p, post)); edges.append((p, post))
                nxt.append(p)
        layer = list(dict.fromkeys(nxt))
        if not layer: break
    return edges, first


def draw_route(img, view, edges, first_healthy, fired_now, t_now, show_breaks=True):
    """Overlay the route on a brain picture (numpy RGB). A link lights up once brain time passes the moment its target
    fired; links into a neuron that is silent in the run on screen are drawn broken once that moment has passed."""
    if not edges: return img
    im = Image.fromarray(img).convert("RGBA"); ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    px, py, vis = view.px, view.py, view.vis
    lit_nodes = set()
    for pre, post in edges:
        if not (vis[pre] and vis[post]): continue
        a, b = (int(px[pre]), int(py[pre])), (int(px[post]), int(py[post]))
        due = first_healthy[post] <= t_now
        if not due:
            d.line((a, b), fill=(150, 170, 210, 90), width=2)
        elif fired_now[pre] and fired_now[post]:
            d.line((a, b), fill=(120, 230, 255, 110), width=11); d.line((a, b), fill=(235, 250, 255, 245), width=3)
            lit_nodes |= {pre, post}
        elif show_breaks:                                               # broken: dashes, then a cross at the gap
            n = 8
            for s in range(0, n, 2):
                p0 = (a[0] + (b[0] - a[0]) * s / n, a[1] + (b[1] - a[1]) * s / n)
                p1 = (a[0] + (b[0] - a[0]) * (s + 1) / n, a[1] + (b[1] - a[1]) * (s + 1) / n)
                d.line((p0, p1), fill=(255, 120, 110, 230), width=3)
            m = ((a[0] + b[0]) // 2, (a[1] + b[1]) // 2)
            d.line((m[0] - 8, m[1] - 8, m[0] + 8, m[1] + 8), fill=(255, 90, 80, 255), width=4)
            d.line((m[0] - 8, m[1] + 8, m[0] + 8, m[1] - 8), fill=(255, 90, 80, 255), width=4)
    for n_ in lit_nodes:
        x, y = int(px[n_]), int(py[n_]); d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(240, 252, 255, 245))
    return np.asarray(Image.alpha_composite(im, ov).convert("RGB"))


# ------------------------------------------------------------------------------------------------ presenter mode
PRESENTER = {
    "phase2": [
        (2.5, "S", "1 / 6   Sugar on the tongue: taste neurons fire, the feeding neuron MN9 crosses its bar, and the fly EATS."),
        (4.0, "V", "2 / 6   Water: the other taste neurons drive the same feeding neuron, and the fly DRINKS."),
        (4.0, "B", "3 / 6   Sugar mixed with bitter: bitter neurons brake the feeding neuron, and the fly REFUSES."),
        (4.0, "L", "4 / 6   A looming shadow: looming detectors drive the giant fibre DNp01, and the fly ESCAPES."),
        (4.0, "DOWN", "5 / 6   Something approaching head-on: LC16 drives the moonwalker neurons, and the fly BACKS UP."),
        (4.0, "2", "6 / 6   A threat on the right eye: the left steering neuron DNa02 fires, and the fly TURNS AWAY."),
    ],
    "phase3": [
        (2.5, "L", "1 / 5   The healthy fly: a looming shadow drives the giant fibre, and it escapes."),
        (4.0, "A", "2 / 5   The RED TEAM searches the real brain for the smallest change that stops the escape."),
        (3.5, "L", "3 / 5   Test again: the signal is cut, the giant fibre falls below its bar, and the fly does not escape."),
        (4.0, "D", "4 / 5   The BLUE TEAM cannot undo the damage, so it boosts the surviving neurons instead."),
        (3.5, "L", "5 / 5   Test again: the escape is back, verified on runs the agents never saw."),
        (5.0, "R", "Reset: back to the real, healthy brain."),
    ],
}
PRESENTER["full"] = PRESENTER["phase3"]


# ------------------------------------------------------------------------------------------------ slow-motion wave
def _wave_colours(n=16):
    """purple (early) -> blue -> green -> yellow (late): matplotlib's viridis, so no red or blue-team colours"""
    from matplotlib import colormaps
    cm = colormaps["viridis"]; return [tuple(float(c) for c in cm(0.05 + 0.95 * k / (n - 1))[:3]) for k in range(n)]


_WC = None


def wave_frame(view, first_t, t_now, readouts, total_ms=300.0):
    """Brain picture for the slow-motion replay: every neuron that has fired by t_now is lit in the colour of the moment
    it FIRST fired (purple early ... yellow late), and stays lit; a clock and a colour bar are drawn on top."""
    global _WC
    if _WC is None: _WC = _wave_colours()
    img = view.base.copy(); n = len(_WC)
    done = np.flatnonzero(np.isfinite(first_t) & (first_t <= t_now) & view.vis)
    if done.size:
        b = np.minimum((first_t[done] / total_ms * n).astype(int), n - 1)
        for k in range(n):
            idx = done[b == k]
            if idx.size: view._splat(img, idx, _WC[k], size=1.6)
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for r in readouts:
        if view.vis[r]:
            x, y = int(view.px[r]), int(view.py[r]); fired = bool(np.isfinite(first_t[r]) and first_t[r] <= t_now)
            d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=(51, 255, 77) if fired else None, outline=(51, 255, 77), width=2)
    W, H = im.size; f = view.font
    d.text((10, 8), f"SLOW MOTION  t = {t_now:5.1f} ms of {total_ms:.0f}", fill=(240, 240, 245), font=f)
    d.text((10, 28), f"{done.size:,} neurons have fired so far", fill=(255, 217, 89), font=f)
    x0, x1, y0 = 40, W - 40, H - 30                                      # colour bar: when each neuron first fired
    for k, c in enumerate(_WC):
        xa = x0 + (x1 - x0) * k / n; xb = x0 + (x1 - x0) * (k + 1) / n
        d.rectangle((xa, y0, xb, y0 + 10), fill=tuple(int(255 * v) for v in c))
    xt = x0 + (x1 - x0) * min(t_now / total_ms, 1.0); d.line((xt, y0 - 4, xt, y0 + 14), fill=(255, 255, 255), width=2)
    d.text((x0, y0 - 20), "first spike: 0 ms", fill=(200, 200, 210), font=f)
    lab = f"{total_ms:.0f} ms"; d.text((x1 - d.textlength(lab, font=f), y0 - 20), lab, fill=(200, 200, 210), font=f)
    return np.asarray(im)


# ------------------------------------------------------------------------------------------------ side by side
def label_half(img, title, hz, bar, colour):
    """title and output rate on one half of the side-by-side view"""
    im = Image.fromarray(img); d = ImageDraw.Draw(im)
    from PIL import ImageFont
    try: f = ImageFont.truetype("arialbd.ttf", 17); f2 = ImageFont.truetype("arial.ttf", 15)
    except Exception: f = f2 = ImageFont.load_default()
    d.rectangle((0, 0, im.size[0], 30), fill=(14, 16, 24)); d.text((10, 6), title, fill=colour, font=f)
    if hz is not None:
        ok = hz >= bar; t = f"output {hz:.0f} Hz" + ("  (fires)" if ok else "  (silent)")
        d.text((10, im.size[1] - 24), t, fill=(51, 255, 77) if ok else (235, 120, 120), font=f2)
    return np.array(im)                                                   # a writable copy (the caller draws a divider)
