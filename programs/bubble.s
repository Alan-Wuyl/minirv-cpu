# bubble.s -- bubble sort 6 numbers in memory, then check the order
# expect: a0 = 1     (1 means sorted)
# expect: a1 = -7    (smallest)
# expect: a2 = 90    (largest)
        li   t0, 42
        sw   t0, 0(x0)
        li   t0, -7
        sw   t0, 4(x0)
        li   t0, 90
        sw   t0, 8(x0)
        li   t0, 3
        sw   t0, 12(x0)
        li   t0, 15
        sw   t0, 16(x0)
        li   t0, 0
        sw   t0, 20(x0)

        li   s0, 5              # outer loop: 5 passes
outer:  li   s1, 0              # p = 0
        mv   s2, s0             # inner count
inner:  lw   t0, 0(s1)          # a = mem[p]
        lw   t1, 4(s1)          # b = mem[p+1]
        slt  t2, t1, t0         # swap if b < a
        beq  t2, x0, noswap
        sw   t1, 0(s1)
        sw   t0, 4(s1)
noswap: addi s1, s1, 4
        addi s2, s2, -1
        bne  s2, x0, inner
        addi s0, s0, -1
        bne  s0, x0, outer

        # check mem[i] <= mem[i+1] for every pair
        li   a0, 1
        li   s1, 0
        li   s2, 5
check:  lw   t0, 0(s1)
        lw   t1, 4(s1)
        slt  t2, t1, t0
        beq  t2, x0, ok
        li   a0, 0
ok:     addi s1, s1, 4
        addi s2, s2, -1
        bne  s2, x0, check
        lw   a1, 0(x0)
        lw   a2, 20(x0)
        halt
