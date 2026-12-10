`timescale 1ns/1ps
// imm_gen.v -- Immediate generator
// Collects the immediate bits from the instruction and sign-extends to 32 bits.
module imm_gen (
    input  wire [31:0] instr,
    input  wire [2:0]  imm_sel,    // immediate format, from control unit
    output reg  [31:0] imm
);
    localparam IMM_I = 3'd0;   // addi, lw        : instr[31:20]
    localparam IMM_S = 3'd1;   // sw              : instr[31:25] + instr[11:7]
    localparam IMM_B = 3'd2;   // beq, bne        : branch offset, bit 0 is always 0
    localparam IMM_J = 3'd3;   // jal             : jump offset, bit 0 is always 0
    localparam IMM_U = 3'd4;   // lui             : upper 20 bits, low 12 are zero

    always @(*) begin
        case (imm_sel)
            IMM_I: imm = {{20{instr[31]}}, instr[31:20]};
            IMM_S: imm = {{20{instr[31]}}, instr[31:25], instr[11:7]};
            IMM_B: imm = {{19{instr[31]}}, instr[31], instr[7], instr[30:25], instr[11:8], 1'b0};
            IMM_J: imm = {{11{instr[31]}}, instr[31], instr[19:12], instr[20], instr[30:21], 1'b0};
            IMM_U: imm = {instr[31:12], 12'd0};
            default: imm = 32'd0;
        endcase
    end
endmodule
