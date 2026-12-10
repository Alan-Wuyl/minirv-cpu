#!/usr/bin/env python3
"""iss.py -- instruction set simulator, used as the golden model.

Runs the same program in Python, following the RISC-V spec, and prints
a trace in the same format as the testbench. If the RTL trace matches it
line by line, the hardware did the same thing.
"""
import sys

MASK = 0xFFFFFFFF


def sext(v, bits):
    """Sign-extend a `bits`-wide two's complement value to a Python int."""
    return v - (1 << bits) if v & (1 << (bits - 1)) else v


def signed(v):
    return sext(v & MASK, 32)


def run(words, max_steps=10000):
    regs = [0] * 32
    dmem = {}
    pc, trace, steps = 0, [], 0
    while steps < max_steps:
        ins = words[pc >> 2] if (pc >> 2) < len(words) else 0x6F
        if ins == 0x6F:                      # halt
            return trace, regs, dmem
        opc, rd = ins & 0x7F, (ins >> 7) & 0x1F
        f3, rs1, rs2 = (ins >> 12) & 7, (ins >> 15) & 0x1F, (ins >> 20) & 0x1F
        f7 = ins >> 25
        a, b = regs[rs1], regs[rs2]
        imm_i = sext(ins >> 20, 12)
        imm_s = sext(((ins >> 25) << 5) | ((ins >> 7) & 0x1F), 12)
        imm_b = sext((((ins >> 31) & 1) << 12) | (((ins >> 7) & 1) << 11)
                     | (((ins >> 25) & 0x3F) << 5) | (((ins >> 8) & 0xF) << 1), 13)
        imm_j = sext((((ins >> 31) & 1) << 20) | (((ins >> 12) & 0xFF) << 12)
                     | (((ins >> 20) & 1) << 11) | (((ins >> 21) & 0x3FF) << 1), 21)
        next_pc, wb = pc + 4, None

        def alu(x, y, sub=False):
            return {0: (x - y) if sub else (x + y), 7: x & y, 6: x | y,
                    2: int(signed(x) < signed(y))}[f3] & MASK

        if opc == 0x33:   wb = alu(a, b, sub=(f3 == 0 and f7 == 0x20))
        elif opc == 0x13: wb = alu(a, imm_i & MASK)
        elif opc == 0x03: wb = dmem.get((a + imm_i) & MASK & ~3, 0)
        elif opc == 0x23: dmem[(a + imm_s) & MASK & ~3] = b
        elif opc == 0x63:
            if (a == b) == (f3 == 0):
                next_pc = pc + imm_b
        elif opc == 0x6F: wb, next_pc = pc + 4, pc + imm_j
        elif opc == 0x37: wb = ins & 0xFFFFF000
        if wb is not None and rd != 0:
            regs[rd] = wb & MASK
            trace.append(f"{pc:08x} x{rd} {regs[rd]:08x}")
        pc = next_pc & MASK
        steps += 1
    raise RuntimeError("ISS timeout")


if __name__ == "__main__":
    words = [int(l, 16) for l in open(sys.argv[1]) if l.strip()]
    trace, regs, _ = run(words)
    print("\n".join(trace))
