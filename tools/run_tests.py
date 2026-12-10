#!/usr/bin/env python3
"""run_tests.py -- regression runner.
For every program in programs/:
  1) assemble it to hex
  2) run the Python golden model (iss.py) -> golden trace
  3) run the RTL in Icarus Verilog -> rtl trace + perf counters
  4) compare the traces line by line, then check the "# expect: reg = value" lines
"""
import glob, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import asm, iss  # noqa: E402

BUILD = os.path.join(ROOT, "build")
RTL = sorted(glob.glob(os.path.join(ROOT, "rtl", "*.v"))) + [os.path.join(ROOT, "tb", "tb_minirv.v")]


def main():
    os.makedirs(BUILD, exist_ok=True)
    simv = os.path.join(BUILD, "simv")
    subprocess.run(["iverilog", "-g2005", "-Wall", "-o", simv] + RTL, check=True)
    progs = sys.argv[1:] or sorted(glob.glob(os.path.join(ROOT, "programs", "*.s")))
    failed = 0
    for src in progs:
        name = os.path.splitext(os.path.basename(src))[0]
        text = open(src).read()
        words = asm.assemble(text)
        hexf = os.path.join(BUILD, name + ".hex")
        open(hexf, "w").write("\n".join(f"{w:08x}" for w in words) + "\n")

        golden, regs, _ = iss.run(words)
        tracef = os.path.join(BUILD, name + ".trace")
        out = subprocess.run(["vvp", "-n", simv, f"+PROG={hexf}", f"+TRACE={tracef}"],
                             capture_output=True, text=True).stdout
        rtl = [l.strip() for l in open(tracef) if l.strip()]
        perf = re.search(r"\[PERF\].*", out)

        errors = []
        if "TIMEOUT" in out:
            errors.append("RTL did not halt")
        for i, (g, r) in enumerate(zip(golden, rtl)):
            if g != r:
                errors.append(f"trace mismatch at write #{i}: golden '{g}' vs rtl '{r}'")
                break
        if len(golden) != len(rtl):
            errors.append(f"trace length differs: golden {len(golden)} vs rtl {len(rtl)}")
        # expected values (last value written to each register in the RTL trace)
        final = {}
        for l in rtl:
            _, rd, val = l.split()
            final[int(rd[1:])] = int(val, 16)
        for m in re.finditer(r"#\s*expect:\s*(\w+)\s*=\s*(-?\w+)", text):
            r, want = asm.reg(m.group(1)), int(m.group(2), 0) & 0xFFFFFFFF
            got = final.get(r, 0)
            if got != want:
                errors.append(f"{m.group(1)} = {got:#x}, expected {want:#x}")

        status = "PASS" if not errors else "FAIL"
        failed += bool(errors)
        print(f"[{status}] {name:<10} {len(rtl):>4} reg writes  {perf.group(0)[7:] if perf else ''}")
        for e in errors:
            print("        " + e)
    print(f"\n{len(progs) - failed}/{len(progs)} tests passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
