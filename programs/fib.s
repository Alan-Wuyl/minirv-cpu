# fib.s -- store the first Fibonacci numbers in memory, then load f(12) into a0
# expect: a0 = 144
        li   t0, 0          # f(n-2)
        li   t1, 1          # f(n-1)
        li   t2, 0          # memory pointer
        li   t3, 12         # counter
        sw   t0, 0(t2)
loop:   add  t4, t0, t1     # f(n) = f(n-1) + f(n-2)
        mv   t0, t1
        mv   t1, t4
        addi t2, t2, 4
        sw   t0, 0(t2)
        addi t3, t3, -1
        bne  t3, x0, loop
        lw   a0, 48(x0)     # mem[12] = f(12) = 144
        halt
