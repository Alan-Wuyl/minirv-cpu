`timescale 1ns/1ps
// imem.v -- Instruction memory (read-only, combinational read).
// The program is loaded from a hex file with $readmemh (+PROG=file.hex).
module imem #(
    parameter DEPTH = 256                // 256 words = 1 KB
) (
    input  wire [31:0] addr,             // byte address (PC)
    output wire [31:0] instr
);
    reg [31:0] mem [0:DEPTH-1];
    reg [1023:0] prog;
    integer i;
    initial begin
        for (i = 0; i < DEPTH; i = i + 1) mem[i] = 32'h0000_006f; // fill with "jal x0,0" (halt)
        if ($value$plusargs("PROG=%s", prog))
            $readmemh(prog, mem);
    end
    // PC is a byte address and each instruction is 4 bytes, so drop the low 2 bits
    assign instr = mem[addr[9:2]];
endmodule
