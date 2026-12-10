#!/usr/bin/env python3
"""mutate.py -- check that the tests can actually catch bugs.

Puts one small bug into a copy of the RTL at a time and runs the
regression. Every bug should make at least one test fail ("caught").
"""
import os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

BUGS = [
    ("rtl/alu.v",      "($signed(a) < $signed(b))", "(a < b)",            "slt compares unsigned"),
    ("rtl/alu.v",      "ALU_SUB: result = a - b;",  "ALU_SUB: result = b - a;", "sub operands swapped"),
    ("rtl/regfile.v",  "if (we && (rd != 5'd0))",   "if (rd != 5'd0)",    "write enable ignored"),
    # note: removing only the x0 write guard is NOT caught, because the read
    # port also forces x0 to 0. The two guards back each other up.
    ("rtl/imm_gen.v",  "{{20{instr[31]}}, instr[31:20]}", "{20'd0, instr[31:20]}", "I-imm zero-extended"),
    ("rtl/imm_gen.v",  "instr[11:8], 1'b0}",        "instr[11:8], 1'b1}", "B-imm bit 0 wrong"),
    ("rtl/control.v",  "branch_ne = (funct3 == 3'b001);", "branch_ne = 1'b0;", "bne acts like beq"),
    ("rtl/minirv_top.v", "(result_src == 2'd2) ? pc_plus4", "(result_src == 2'd2) ? pc", "jal saves PC, not PC+4"),
]


def main():
    missed = 0
    for path, old, new, desc in BUGS:
        tmp = tempfile.mkdtemp()
        work = os.path.join(tmp, "m")
        shutil.copytree(ROOT, work, ignore=shutil.ignore_patterns("build", ".git"))
        f = os.path.join(work, path)
        src = open(f).read()
        assert old in src, f"pattern not found in {path}: {old}"
        open(f, "w").write(src.replace(old, new, 1))
        r = subprocess.run([sys.executable, os.path.join(work, "tools", "run_tests.py")],
                           capture_output=True, text=True)
        caught = r.returncode != 0
        missed += not caught
        print(f"[{'caught' if caught else 'MISSED'}] {desc}")
        shutil.rmtree(tmp)
    print(f"\n{len(BUGS) - missed}/{len(BUGS)} injected bugs caught")
    sys.exit(1 if missed else 0)


if __name__ == "__main__":
    main()
