#!/usr/bin/env python3
"""plot_wave.py -- draw a few signals from a VCD file as a PNG.

I don't have GTKWave on every machine, and a picture in the README is
nice, so this reads the VCD by hand and draws it with matplotlib.
usage: python3 tools/plot_wave.py build/minirv.vcd docs/wave_sum.png [start_ns] [end_ns]
"""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SIGNALS = ["clk", "pc", "instr", "rd", "result", "reg_write", "branch_taken"]
SCOPE = {"clk": "tb_minirv"}           # everything else lives in tb_minirv.dut


def read_vcd(path, wanted):
    ids, width, scope, changes, t = {}, {}, [], {}, 0
    with open(path) as f:
        for line in f:
            tok = line.split()
            if not tok:
                continue
            if tok[0] == "$scope":
                scope.append(tok[2])
            elif tok[0] == "$upscope":
                scope.pop()
            elif tok[0] == "$var":
                code, name = tok[3], tok[4]
                want_scope = SCOPE.get(name, "dut")
                if name in wanted and scope and scope[-1] == want_scope:
                    ids.setdefault(code, name)
                    width[name] = int(tok[2])
            elif tok[0].startswith("#"):
                t = int(tok[0][1:])
            elif tok[0][0] in "01xz" and tok[0][1:] in ids:
                changes.setdefault(ids[tok[0][1:]], []).append((t, tok[0][0]))
            elif tok[0][0] == "b" and len(tok) == 2 and tok[1] in ids:
                changes.setdefault(ids[tok[1]], []).append((t, tok[0][1:]))
    return changes, width


def main():
    vcd, out = sys.argv[1], sys.argv[2]
    t0 = int(sys.argv[3]) * 1000 if len(sys.argv) > 3 else 20_000     # ps
    t1 = int(sys.argv[4]) * 1000 if len(sys.argv) > 4 else 140_000
    ch, width = read_vcd(vcd, SIGNALS)

    fig, ax = plt.subplots(figsize=(13, 0.55 * len(SIGNALS) + 0.6))
    for row, name in enumerate(SIGNALS):
        y = len(SIGNALS) - 1 - row
        ax.text(t0 - 1500, y + 0.35, name, ha="right", va="center", family="monospace", fontsize=9)
        pts = [(t, v) for t, v in ch.get(name, [])]
        # value at t0 plus every change inside the window
        before = [p for p in pts if p[0] <= t0]
        seg = ([(t0, before[-1][1])] if before else []) + [p for p in pts if t0 < p[0] < t1]
        seg.append((t1, None))
        # drop "changes" that don't change anything (clk edges re-dump some nets)
        seg = [p for i, p in enumerate(seg) if i == 0 or p[1] != seg[i - 1][1]]
        for (ta, va), (tb, _) in zip(seg, seg[1:]):
            if width.get(name, 1) == 1:                        # 1-bit signal
                lvl = y + (0.7 if va == "1" else 0.0)
                ax.plot([ta, tb], [lvl, lvl], color="tab:blue", lw=1.2)
                if tb < t1:
                    ax.plot([tb, tb], [y, y + 0.7], color="tab:blue", lw=1.2)
            else:                                              # bus: box with hex value
                ax.plot([ta, tb], [y, y], color="tab:green", lw=1)
                ax.plot([ta, tb], [y + 0.7, y + 0.7], color="tab:green", lw=1)
                ax.plot([ta, ta], [y, y + 0.7], color="tab:green", lw=1)
                try:
                    txt = f"{int(va, 2):x}"
                except ValueError:
                    txt = "x"
                if tb - ta > 4000:
                    ax.text((ta + tb) / 2, y + 0.35, txt, ha="center", va="center",
                            family="monospace", fontsize=7)
    ax.set_xlim(t0 - 14000, t1)
    ax.set_ylim(-0.3, len(SIGNALS))
    ax.set_yticks([])
    ax.set_xlabel("time (ns)")
    ax.set_xticks(range(t0, t1 + 1, 10_000))
    ax.set_xticklabels([str(x // 1000) for x in range(t0, t1 + 1, 10_000)])
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    plt.tight_layout()
    plt.savefig(out, dpi=130)
    print("wrote", out)


if __name__ == "__main__":
    main()
