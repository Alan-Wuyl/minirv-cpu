# isa_test.s -- touch every instruction at least once
# (negative numbers, writes to x0, jal return address, lui)
# expect: a0 = 0x12345678
# expect: a1 = 1
# expect: a2 = 0
# expect: s0 = 77
# expect: ra = 52       (jal is at 48, so ra = 48 + 4)
        lui  a0, 0x12345
        ori  a0, a0, 0x678      # a0 = 0x12345678
        li   t0, -5
        li   t1, 3
        slt  a1, t0, t1         # -5 < 3 (signed) -> 1
        slti a2, t1, -1         # 3 < -1 -> 0
        sub  t2, t1, t0         # 3 - (-5) = 8
        and  t3, t2, t1         # 8 & 3 = 0
        andi t4, t0, 0xF        # 0xFFFFFFFB & 0xF = 0xB
        or   t5, t3, t4
        addi x0, x0, 5          # write to x0 should be ignored
        add  t6, x0, x0
        jal  ra, func           # no jalr yet, so func jumps back with a label
back_here:
        beq  s0, x0, fail
        halt
fail:   li   s0, -1
        halt
func:   li   s0, 77
        jal  x0, back
back:   beq  t6, x0, ret
        li   s0, -2
ret:    j    back_here
