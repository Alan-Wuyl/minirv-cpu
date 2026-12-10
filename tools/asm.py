#!/usr/bin/env python3
"""asm.py -- tiny assembler for MiniRV. Turns a .s file into a hex file for $readmemh.

Two passes:
  pass 1: record the address of every label
  pass 2: encode each instruction (branch/jump offset = label address - current PC)
usage: python3 asm.py prog.s prog.hex
"""
import re
import sys

REGS = {f"x{i}": i for i in range(32)}
ABI = ["zero", "ra", "sp", "gp", "tp", "t0", "t1", "t2", "s0", "s1",
       "a0", "a1", "a2", "a3", "a4", "a5", "a6", "a7",
       "s2", "s3", "s4", "s5", "s6", "s7", "s8", "s9", "s10", "s11",
       "t3", "t4", "t5", "t6"]
REGS.update({name: i for i, name in enumerate(ABI)})

# name -> (format, opcode, funct3, funct7)
OPS = {
    "add":  ("R", 0b0110011, 0b000, 0b0000000),
    "sub":  ("R", 0b0110011, 0b000, 0b0100000),
    "and":  ("R", 0b0110011, 0b111, 0b0000000),
    "or":   ("R", 0b0110011, 0b110, 0b0000000),
    "slt":  ("R", 0b0110011, 0b010, 0b0000000),
    "addi": ("I", 0b0010011, 0b000, None),
    "andi": ("I", 0b0010011, 0b111, None),
    "ori":  ("I", 0b0010011, 0b110, None),
    "slti": ("I", 0b0010011, 0b010, None),
    "lw":   ("L", 0b0000011, 0b010, None),
    "sw":   ("S", 0b0100011, 0b010, None),
    "beq":  ("B", 0b1100011, 0b000, None),
    "bne":  ("B", 0b1100011, 0b001, None),
    "jal":  ("J", 0b1101111, None, None),
    "lui":  ("U", 0b0110111, None, None),
}


def reg(tok):
    return REGS[tok.strip()]


def imm_val(tok, labels, pc):
    tok = tok.strip()
    if tok in labels:
        return labels[tok] - pc          # label -> PC-relative offset
    return int(tok, 0)


def check_range(v, bits, signed=True):
    lo, hi = (-(1 << (bits - 1)), (1 << (bits - 1)) - 1) if signed else (0, (1 << bits) - 1)
    if not lo <= v <= hi:
        raise ValueError(f"immediate {v} out of {bits}-bit range")


def encode(op, args, labels, pc):
    fmt, opc, f3, f7 = OPS[op]
    if fmt == "R":
        rd, rs1, rs2 = map(reg, args)
        return (f7 << 25) | (rs2 << 20) | (rs1 << 15) | (f3 << 12) | (rd << 7) | opc
    if fmt == "I":
        rd, rs1 = reg(args[0]), reg(args[1])
        imm = imm_val(args[2], labels, pc); check_range(imm, 12)
        return ((imm & 0xFFF) << 20) | (rs1 << 15) | (f3 << 12) | (rd << 7) | opc
    if fmt in ("L", "S"):                # lw rd, off(rs1)  /  sw rs2, off(rs1)
        m = re.fullmatch(r"\s*(-?\w+)\s*\(\s*(\w+)\s*\)\s*", args[1])
        imm, rs1 = int(m.group(1), 0), reg(m.group(2)); check_range(imm, 12)
        r = reg(args[0])
        if fmt == "L":
            return ((imm & 0xFFF) << 20) | (rs1 << 15) | (f3 << 12) | (r << 7) | opc
        return (((imm >> 5) & 0x7F) << 25) | (r << 20) | (rs1 << 15) | (f3 << 12) | ((imm & 0x1F) << 7) | opc
    if fmt == "B":
        rs1, rs2 = reg(args[0]), reg(args[1])
        off = imm_val(args[2], labels, pc); check_range(off, 13)
        return ((((off >> 12) & 1) << 31) | (((off >> 5) & 0x3F) << 25) | (rs2 << 20) | (rs1 << 15)
                | (f3 << 12) | (((off >> 1) & 0xF) << 8) | (((off >> 11) & 1) << 7) | opc)
    if fmt == "J":
        rd = reg(args[0])
        off = imm_val(args[1], labels, pc); check_range(off, 21)
        return ((((off >> 20) & 1) << 31) | (((off >> 1) & 0x3FF) << 21) | (((off >> 11) & 1) << 20)
                | (((off >> 12) & 0xFF) << 12) | (rd << 7) | opc)
    if fmt == "U":
        rd = reg(args[0]); imm = int(args[1], 0); check_range(imm, 20, signed=False)
        return (imm << 12) | (rd << 7) | opc
    raise ValueError(op)


def expand(op, args):
    """Expand pseudo-instructions into real ones."""
    if op == "li":                       # only 12-bit values for now
        return [("addi", [args[0], "x0", args[1]])]
    if op == "mv":   return [("addi", [args[0], args[1], "0"])]
    if op == "nop":  return [("addi", ["x0", "x0", "0"])]
    if op == "j":    return [("jal", ["x0", args[0]])]
    if op == "halt": return [("jal", ["x0", "0"])]      # jump to itself = halt
    return [(op, args)]


def parse(text):
    """Returns [(line_no, op, args)] and a dict of labels."""
    insts, labels = [], {}
    for lineno, line in enumerate(text.splitlines(), 1):
        line = line.split("#")[0].strip()
        while ":" in line:               # a label can share a line with an instruction
            label, line = line.split(":", 1)
            labels[label.strip()] = len(insts) * 4
            line = line.strip()
        if not line:
            continue
        op, _, rest = line.partition(" ")
        args = [a.strip() for a in rest.split(",")] if rest.strip() else []
        for item in expand(op.lower(), args):
            insts.append((lineno,) + item)
    return insts, labels


def assemble(text):
    insts, labels = parse(text)          # pass 1
    words = []
    for i, (lineno, op, args) in enumerate(insts):   # pass 2
        try:
            words.append(encode(op, args, labels, i * 4) & 0xFFFFFFFF)
        except Exception as e:
            raise SystemExit(f"line {lineno}: {op} {', '.join(args)}: {e}")
    return words


if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    words = assemble(open(src).read())
    with open(out, "w") as f:
        f.write("\n".join(f"{w:08x}" for w in words) + "\n")
    print(f"{src}: {len(words)} instructions -> {out}")
