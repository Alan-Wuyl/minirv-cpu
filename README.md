# MiniRV

[![test](https://github.com/Alan-Wuyl/minirv-cpu/actions/workflows/test.yml/badge.svg)](https://github.com/Alan-Wuyl/minirv-cpu/actions/workflows/test.yml)

A small single-cycle RISC-V CPU in Verilog. It runs a subset of RV32I (15 instructions),
which is enough for loops, arrays, function calls and a bubble sort.

I made this to learn how a CPU actually works after going through the HDLBits basics.
The CPU itself is simple on purpose. Most of the effort went into testing it properly:
every program is also run on a Python model of the ISA, and the two have to agree on
every single register write.

## Supported instructions

| Type | Instructions |
|---|---|
| R-type | `add` `sub` `and` `or` `slt` |
| I-type | `addi` `andi` `ori` `slti` |
| Memory | `lw` `sw` |
| Branch | `beq` `bne` |
| Jump | `jal` |
| Upper imm | `lui` |

The assembler also takes a few pseudo-instructions: `li` (small values), `mv`, `nop`, `j`, `halt`.
There is no halt in RISC-V, so `halt` is just `jal x0, 0` (jump to itself) and the testbench stops when it sees it.

## Block diagram

```mermaid
flowchart LR
    PC[PC] --> IMEM[Instruction memory]
    IMEM -- instr --> CTRL[Control]
    IMEM -- rs1, rs2, rd --> RF[Register file]
    IMEM --> IMM[Imm gen]
    RF -- rs1_data --> ALU
    RF -- rs2_data --> MUXB((mux))
    IMM --> MUXB
    MUXB --> ALU
    ALU -- address --> DMEM[Data memory]
    RF -- rs2_data --> DMEM
    ALU --> WB((write-back mux))
    DMEM --> WB
    IMM --> WB
    PC -- PC+4 --> WB
    WB --> RF
    ALU -- zero --> NPC[next PC logic]
    IMM --> NPC
    NPC --> PC
    CTRL -.-> RF
    CTRL -.-> MUXB
    CTRL -.-> ALU
    CTRL -.-> DMEM
    CTRL -.-> WB
    CTRL -.-> NPC
```

Dotted lines are control signals. Every instruction finishes in one clock cycle. The datapath follows the single-cycle design
in Harris & Harris, *Digital Design and Computer Architecture: RISC-V Edition*, cut down to the
instructions above.

| File | What it is |
|---|---|
| `rtl/alu.v` | add / sub / and / or / slt, plus a `zero` flag for branches |
| `rtl/regfile.v` | 32 x 32-bit registers, 2 read ports, 1 write port, x0 is always 0 |
| `rtl/imm_gen.v` | puts the immediate bits back together and sign-extends them (I/S/B/J/U) |
| `rtl/control.v` | decodes opcode/funct3/funct7 into control signals |
| `rtl/imem.v`, `rtl/dmem.v` | instruction and data memory (1 KB each) |
| `rtl/minirv_top.v` | PC, next-PC logic, and the wiring between everything |

## How I test it

```
prog.s --asm.py--> prog.hex --+--> iss.py (Python golden model) ---> expected trace
                              |
                              +--> iverilog: CPU + testbench -----> RTL trace
                                                                         |
                               compare line by line, check "# expect:" values
```

- **`tools/asm.py`** – a small two-pass assembler I wrote so I don't have to hand-encode instructions
  (B-type and J-type immediates are scrambled, doing that by hand is painful).
- **`tools/iss.py`** – an instruction set simulator in Python. It's the same fetch/decode/execute loop,
  just written as software. It's written separately from the Verilog so both are unlikely to have the same bug.
- **Trace compare** – the testbench writes one line per register write (`PC reg value`).
  If anything differs from the Python model, the test fails and tells me which instruction it was.
- **Expected values** – each test program has lines like `# expect: a0 = 55`, in case both sides are wrong.
- **Mutation check** – `make mutate` puts small bugs into the RTL on purpose (wrong sign in `slt`,
  `bne` behaving like `beq`, `jal` saving the wrong return address, ...) and checks that the tests catch each one.
  One thing I found this way: removing the "don't write x0" check is *not* caught, because the read port
  also forces x0 to 0. So the two checks cover for each other.
- Everything runs on GitHub Actions on every push (lint with Verilator, tests, mutation check).

### Results

```
$ make test
[PASS] bubble      127 reg writes  cycles=196  branches=45  taken=29
[PASS] fib          65 reg writes  cycles=90  branches=12  taken=11
[PASS] isa_test     13 reg writes  cycles=18  branches=2  taken=1
[PASS] sum          23 reg writes  cycles=33  branches=10  taken=9

4/4 tests passed
```

Since it's single-cycle, cycles = instructions (CPI is exactly 1). The cost is that the clock period
has to be long enough for the slowest instruction (`lw`).

### Waveform

`sum.s` running (the loop `add / addi / bne` at PC 0xc-0x14). You can see `branch_taken` go high on
`bne`, PC jump back to 0xc, and `reg_write` stay low for the branch because it doesn't write a register.

![waveform of sum.s](docs/wave_sum.png)

## Running it

Needs [Icarus Verilog](https://github.com/steveicarus/iverilog) and Python 3.
`make lint` needs Verilator, and the waveform picture needs matplotlib.

```bash
sudo apt install iverilog verilator   # or: brew install icarus-verilog verilator
make test                 # run all programs in programs/
make wave PROG=bubble     # build/minirv.vcd + docs/wave_bubble.png (or open the vcd in GTKWave)
make mutate               # check the tests catch injected bugs
```

To add a program, drop a `.s` file into `programs/` with some `# expect:` lines and run `make test`.

## Limitations / what I'd do next

- No `jalr`, so functions can't really return (`isa_test.s` jumps back with a label). Adding `jalr` is the next step.
- Only word loads/stores (no `lb`/`sb`/`lh`/`sh`), no shifts, no `xor`, no `sltu`.
- No exceptions or interrupts. Unknown instructions just do nothing.
- Memories are plain Verilog arrays with combinational read, fine for simulation but not how real SRAM works.
- I'd like to turn this into a 5-stage pipeline with forwarding and hazard detection, and then run the
  official [riscv-tests](https://github.com/riscv-software-src/riscv-tests).
