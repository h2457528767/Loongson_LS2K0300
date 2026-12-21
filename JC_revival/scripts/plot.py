#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JC（Jaynes-Cummings）塌缩-复苏可视化 —— 标准库 SVG

不依赖 matplotlib / numpy / X11 / freetype，
输出矢量图

输入：
    jc_coh25.dat  jc_coh100.dat  jc_fock25.dat  jc_thermal25.dat   两列: t  <sigma_z>(t)
    jc_pn.dat                                                      三列: n  p_n(coherent)  p_n(thermal)

输出:
    jc_collapse_revival.svg   2x2 四个工况的 <sigma_z>(t)
    jc_pn.svg                 相干态 vs 热态的光子数分布 p_n
    jc_plots.html             两张图的预览页

用法:
    python3 plot_svg.py                  # 数据
    python3 plot_svg.py --outdir out     # 输出到指定目录
"""

import argparse
import math
import os
import sys

# ---------------------------------------------------------------- 视觉常量
INK = "#1f2328"
GRID = "#d8dee6"
CURVE = "#2f6f9f"
CRIMSON = "#b3242b"
GREY = "#8c6f6f"
CW = 1.1          # 曲线线宽
FS_TICK, FS_LAB, FS_TITLE = 12, 13, 13


# ---------------------------------------------------------------- 数据读取
def read_columns(fn):
    """读入纯数值文本表，返回列列表；文件缺失或无有效数据返回 None。"""
    if not os.path.isfile(fn):
        return None
    cols = []
    with open(fn, "r", encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            line = raw.strip()
            if not line or line[0] in "#%!;":
                continue
            row, ok = [], True
            for tok in line.replace(",", " ").split():
                try:
                    row.append(float(tok))
                except ValueError:
                    ok = False       # 表头之类的非数值行，整行丢弃
                    break
            if not ok or not row:
                continue
            if not cols:
                cols = [[] for _ in row]
            if len(row) < len(cols):
                continue
            for c, v in zip(cols, row):
                if math.isfinite(v):
                    c.append(v)
    if not cols or len(cols[0]) < 2:
        return None
    n = len(cols[0])
    return [c[:n] for c in cols]


# ---------------------------------------------------------------- 坐标/刻度
def nice_ticks(lo, hi, n=6):
    """返回 (刻度值列表, 步长)，步长取 1/2/2.5/5/10 x 10^k。"""
    if not (hi > lo):
        hi = lo + 1.0
    raw = (hi - lo) / max(1, n)
    mag = 10.0 ** math.floor(math.log10(raw))
    step = 10.0 * mag
    for m in (1.0, 2.0, 2.5, 5.0, 10.0):
        if m * mag >= raw:
            step = m * mag
            break
    out, v = [], math.ceil(lo / step - 1e-9) * step
    while v <= hi + 1e-9 * step:
        out.append(round(v, 12))
        v += step
    return out, step


def tick_label(v, step):
    if abs(v) < abs(step) * 1e-6:
        return "0"
    if abs(v) >= 1e4 or abs(v) < 1e-2:
        return "%.3g" % v
    dec = max(0, -int(math.floor(math.log10(abs(step)))))
    return "%.*f" % (dec, v)


def decimate(xs, ys, max_pts=2400):
    """按桶保留极值的方式抽稀，避免把高频振荡抽成包络失真。"""
    n = len(xs)
    if n <= max_pts:
        return list(xs), list(ys)
    buckets = max(1, max_pts // 2)
    step = n / buckets
    ox, oy, last = [], [], -1
    for b in range(buckets):
        lo, hi = int(b * step), min(n, int((b + 1) * step))
        if hi <= lo:
            continue
        seg = ys[lo:hi]
        i_min, i_max = lo + seg.index(min(seg)), lo + seg.index(max(seg))
        for i in (i_min, i_max) if i_min < i_max else (i_max, i_min):
            if i != last:
                ox.append(xs[i])
                oy.append(ys[i])
                last = i
    return ox, oy


# ---------------------------------------------------------------- SVG 基元
_CID = [0]


def next_cid():
    _CID[0] += 1
    return "cp%d" % _CID[0]


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def rich(parts, fs=FS_TICK):
    """parts = [(文本, 是否下标), ...]，用 tspan 基线偏移实现真下标。"""
    out, shift = [], 0.0
    for txt, is_sub in parts:
        want = 0.30 * fs if is_sub else 0.0
        size = fs * (0.72 if is_sub else 1.0)
        out.append('<tspan dy="%.2f" font-size="%.1f">%s</tspan>'
                   % (want - shift, size, esc(txt)))
        shift = want
    return "".join(out)


class Panel:
    def __init__(self, x0, y0, w, h, xlim, ylim):
        self.x0, self.y0, self.w, self.h = x0, y0, w, h
        self.xlim, self.ylim = xlim, ylim

    def px(self, x):
        span = self.xlim[1] - self.xlim[0] or 1.0
        return self.x0 + (x - self.xlim[0]) * self.w / span

    def py(self, y):
        span = self.ylim[1] - self.ylim[0] or 1.0
        return self.y0 + self.h - (y - self.ylim[0]) * self.h / span


def svg_header(w, h):
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
        'viewBox="0 0 %d %d" font-family="DejaVu Sans, Helvetica, Arial, sans-serif">\n'
        '<style type="text/css"><![CDATA[\n'
        ' text { fill: %s; font-size: %dpx; }\n'
        ' .grid { stroke: %s; stroke-width: 1; }\n'
        ' .spine { stroke: %s; stroke-width: 1.1; }\n'
        ' .alab { font-size: %dpx; }\n'
        ' .ptitle { font-size: %dpx; font-weight: 600; }\n'
        ' .suptitle { font-size: 17px; font-weight: 600; }\n'
        ' .note { font-size: 12px; fill: %s; }\n'
        ']]></style>\n'
        '<rect width="100%%" height="100%%" fill="#ffffff"/>\n'
        % (w, h, w, h, INK, FS_TICK, GRID, INK, FS_LAB, FS_TITLE, CRIMSON)
    )


def frame(p, xlabel="", ylabel_parts=None, nxt=6, nyt=5):
    """网格 + 边框 + 刻度 + 轴标题。"""
    out = []
    xt, xstep = nice_ticks(p.xlim[0], p.xlim[1], nxt)
    yt, ystep = nice_ticks(p.ylim[0], p.ylim[1], nyt)

    for xv in xt:
        X = p.px(xv)
        out.append('<line class="grid" x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f"/>'
                   % (X, p.y0, X, p.y0 + p.h))
    for yv in yt:
        Y = p.py(yv)
        out.append('<line class="grid" x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f"/>'
                   % (p.x0, Y, p.x0 + p.w, Y))

    out.append('<rect class="spine" x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="none"/>'
               % (p.x0, p.y0, p.w, p.h))

    for xv in xt:
        X = p.px(xv)
        out.append('<line class="spine" x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f"/>'
                   % (X, p.y0 + p.h, X, p.y0 + p.h + 5))
        out.append('<text x="%.2f" y="%.2f" text-anchor="middle">%s</text>'
                   % (X, p.y0 + p.h + 19, tick_label(xv, xstep)))
    for yv in yt:
        Y = p.py(yv)
        out.append('<line class="spine" x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f"/>'
                   % (p.x0 - 5, Y, p.x0, Y))
        out.append('<text x="%.2f" y="%.2f" text-anchor="end">%s</text>'
                   % (p.x0 - 9, Y + 4, tick_label(yv, ystep)))

    if xlabel:
        out.append('<text class="alab" x="%.2f" y="%.2f" text-anchor="middle">%s</text>'
                   % (p.x0 + p.w / 2, p.y0 + p.h + 44, esc(xlabel)))
    if ylabel_parts:
        X, Y = p.x0 - 58, p.y0 + p.h / 2
        out.append('<text class="alab" x="%.2f" y="%.2f" text-anchor="middle" '
                   'transform="rotate(-90 %.2f %.2f)">%s</text>'
                   % (X, Y, X, Y, rich(ylabel_parts, FS_LAB)))
    return "".join(out)


def polyline(p, xs, ys, cid, color=CURVE, width=CW):
    pts = " ".join("%.2f,%.2f" % (p.px(x), p.py(y)) for x, y in zip(xs, ys))
    return ('<polyline clip-path="url(#%s)" points="%s" fill="none" stroke="%s" '
            'stroke-width="%.2f" stroke-linejoin="round" stroke-linecap="round"/>'
            % (cid, pts, color, width))


# ---------------------------------------------------------------- 图 1
CASES = [
    ("jc_coh25.dat",     "Coherent state, \u27e8n\u27e9 = 25", 25.0, True),
    ("jc_coh100.dat",    "Coherent state, \u27e8n\u27e9 = 100", 100.0, True),
    ("jc_fock25.dat",    "Fock state, n = 25",                 None,  False),
    ("jc_thermal25.dat", "Thermal state, \u27e8n\u27e9 = 25",  25.0,  False),
]
G = 1.0


def panel_case(x0, y0, w, h, fn, title, nbar, is_coh):
    out = []
    data = read_columns(fn)

    if data is None:
        p = Panel(x0, y0, w, h, (0.0, 1.0), (-1.15, 1.15))
        cid = next_cid()
        out.append('<clipPath id="%s"><rect x="%.2f" y="%.2f" width="%.2f" height="%.2f"/></clipPath>'
                   % (cid, p.x0, p.y0, p.w, p.h))
        out.append(frame(p, "time (units of 1/g)", [("\u27e8\u03c3", 0), ("z", 1), ("\u27e9", 0)]))
        out.append('<text class="note" x="%.2f" y="%.2f" text-anchor="middle">missing: %s</text>'
                   % (p.x0 + p.w / 2, p.y0 + p.h / 2, esc(fn)))
        out.append('<text class="ptitle" x="%.2f" y="%.2f" text-anchor="middle">%s</text>'
                   % (x0 + w / 2, y0 - 16, esc(title)))
        return "".join(out)

    ts, zs = data[0], data[1]
    tmin, tmax = min(ts), max(ts)
    if tmax <= tmin:
        tmax = tmin + 1.0

    p = Panel(x0, y0, w, h, (tmin, tmax), (-1.15, 1.15))
    cid = next_cid()
    out.append('<clipPath id="%s"><rect x="%.2f" y="%.2f" width="%.2f" height="%.2f"/></clipPath>'
               % (cid, p.x0, p.y0, p.w, p.h))
    out.append(frame(p, "time (units of 1/g)", [("\u27e8\u03c3", 0), ("z", 1), ("\u27e9", 0)]))

    xs, ys = decimate(ts, zs)
    out.append(polyline(p, xs, ys, cid))

    # 塌缩时刻 t_c
    tc = math.sqrt(2.0) / G
    if tmin <= tc <= tmax:
        X = p.px(tc)
        out.append('<line clip-path="url(#%s)" x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" '
                   'stroke="%s" stroke-width="0.9" stroke-dasharray="1 3"/>'
                   % (cid, X, p.y0, X, p.y0 + p.h, GREY))
        out.append('<text x="%.2f" y="%.2f" fill="%s" font-size="11">%s</text>'
                   % (X + 4, p.y0 + 14, GREY, rich([("t", 0), ("c", 1)], 11)))

    # 复苏时刻 k t_R（仅相干态）
    if is_coh and nbar:
        tr = 2.0 * math.pi * math.sqrt(nbar) / G
        k = 1
        while k * tr < tmax:
            X = p.px(k * tr)
            out.append('<line clip-path="url(#%s)" x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" '
                       'stroke="%s" stroke-width="0.9" stroke-dasharray="4 3" opacity="0.75"/>'
                       % (cid, X, p.y0, X, p.y0 + p.h, CRIMSON))
            out.append('<text x="%.2f" y="%.2f" fill="%s" font-size="11" text-anchor="middle">%s</text>'
                       % (X, p.y0 + p.h - 6, CRIMSON,
                          rich([("%d" % k, 0), ("t", 0), ("R", 1)], 11)))
            k += 1

    out.append('<text class="ptitle" x="%.2f" y="%.2f" text-anchor="middle">%s</text>'
               % (x0 + w / 2, y0 - 16, esc(title)))
    return "".join(out)


def build_fig1():
    W, H = 1300, 860
    ml, mr, mt, mb = 84, 40, 76, 70
    gx, gy = 100, 96
    pw = (W - ml - mr - gx) / 2.0
    ph = (H - mt - mb - gy) / 2.0

    body = ['<text class="suptitle" x="%.2f" y="36" text-anchor="middle">'
            'Jaynes-Cummings: collapse and revival of Rabi oscillations</text>'
            % (W / 2.0)]
    for i, (fn, title, nbar, is_coh) in enumerate(CASES):
        x0 = ml + (i % 2) * (pw + gx)
        y0 = mt + (i // 2) * (ph + gy)
        body.append(panel_case(x0, y0, pw, ph, fn, title, nbar, is_coh))
    body.append("</svg>\n")
    return svg_header(W, H) + "".join(body)


# ---------------------------------------------------------------- 图 2
def build_fig2():
    data = read_columns("jc_pn.dat")
    if data is None or len(data) < 2:
        return None

    W, H = 900, 470
    x0, y0 = 92.0, 76.0
    w, h = W - x0 - 46, H - y0 - 88

    ns = data[0]
    p_coh = data[1]
    p_th = data[2] if len(data) > 2 else []
    ymax = max(p_coh + (p_th if p_th else [0.0]))

    p = Panel(x0, y0, w, h, (min(ns), max(ns)), (0.0, ymax * 1.10 if ymax > 0 else 1.0))
    cid = next_cid()

    out = [svg_header(W, H)]
    out.append('<clipPath id="%s"><rect x="%.2f" y="%.2f" width="%.2f" height="%.2f"/></clipPath>'
               % (cid, p.x0, p.y0, p.w, p.h))
    out.append('<text class="suptitle" x="%.2f" y="38" text-anchor="middle">'
               'Photon-number distribution: why coherence revives</text>' % (W / 2.0))
    out.append(frame(p, "photon number n", [("p", 0), ("n", 1)], nxt=7, nyt=5))

    series = [(p_coh, "\u25cf", "coherent, \u27e8n\u27e9 = 25  (\u0394n \u2248 5)", CURVE)]
    if p_th:
        series.append((p_th, "\u25a0", "thermal, \u27e8n\u27e9 = 25  (\u0394n \u2248 25)", CRIMSON))

    for ys, marker, _label, color in series:
        n = min(len(ns), len(ys))
        out.append(polyline(p, ns[:n], ys[:n], cid, color=color, width=1.0))
        step = max(1, n // 160)          # 标记点抽稀，避免过密
        r = 2.3
        for i in range(0, n, step):
            X, Y = p.px(ns[i]), p.py(ys[i])
            if marker == "\u25cf":
                out.append('<circle cx="%.2f" cy="%.2f" r="%.1f" fill="%s"/>' % (X, Y, r, color))
            else:
                out.append('<rect x="%.2f" y="%.2f" width="%.1f" height="%.1f" fill="%s"/>'
                           % (X - r, Y - r, 2 * r, 2 * r, color))

    # 图例（右上角，手动绘制）
    lw, lh = 340.0, 56.0
    lx, ly = p.x0 + p.w - lw - 10, p.y0 + 12
    out.append('<rect x="%.2f" y="%.2f" width="%.1f" height="%.1f" fill="#ffffff" '
               'fill-opacity="0.88" stroke="%s" stroke-width="0.9" rx="3"/>'
               % (lx, ly, lw, lh, GRID))
    for i, (_ys, marker, label, color) in enumerate(series):
        yy = ly + 20 + i * 22
        if marker == "\u25cf":
            out.append('<circle cx="%.2f" cy="%.2f" r="2.8" fill="%s"/>' % (lx + 18, yy - 4, color))
        else:
            out.append('<rect x="%.2f" y="%.2f" width="5.6" height="5.6" fill="%s"/>'
                       % (lx + 15.2, yy - 6.8, color))
        out.append('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="%s" stroke-width="1"/>'
                   % (lx + 30, yy - 4, lx + 58, yy - 4, color))
        out.append('<text x="%.2f" y="%.2f">%s</text>' % (lx + 66, yy, esc(label)))

    out.append("</svg>\n")
    return "".join(out)


# ---------------------------------------------------------------- 主流程
def main():
    ap = argparse.ArgumentParser(description="JC 塌缩-复苏图（纯标准库 SVG）")
    ap.add_argument("--outdir", default=".", help="输出目录（默认当前目录）")
    ap.add_argument("--save", action="store_true", help="兼容原脚本参数；本实现总是写文件")
    args = ap.parse_args()
    os.makedirs(args.outdir, exist_ok=True)

    written = []
    f1 = os.path.join(args.outdir, "jc_collapse_revival.svg")
    with open(f1, "w", encoding="utf-8") as fh:
        fh.write(build_fig1())
    written.append(f1)

    svg2 = build_fig2()
    if svg2 is None:
        print("warning: jc_pn.dat 缺失或列数不足，已跳过光子数分布图", file=sys.stderr)
    else:
        f2 = os.path.join(args.outdir, "jc_pn.svg")
        with open(f2, "w", encoding="utf-8") as fh:
            fh.write(svg2)
        written.append(f2)


if __name__ == "__main__":
    main()
