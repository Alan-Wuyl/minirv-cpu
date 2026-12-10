# sum.s -- 1 + 2 + ... + 10, result in a0
# expect: a0 = 55
        li   a0, 0          # sum = 0
        li   t0, 1          # i = 1
        li   t1, 11         # stop value
loop:   add  a0, a0, t0     # sum += i
        addi t0, t0, 1      # i++
        bne  t0, t1, loop   # while i != 11
        halt
