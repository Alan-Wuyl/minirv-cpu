`timescale 1ns/1ps
// alu.v -- Arithmetic Logic Unit
// Pure combinational logic: no clock, output follows the inputs.
module alu (
    input  wire [31:0] a,          // operand A (from rs1)
    input  wire [31:0] b,          // operand B (rs2 or immediate)
    input  wire [2:0]  alu_ctrl,   // which operation, from control unit
    output reg  [31:0] result,
    output wire        zero        // 1 when result == 0, used by beq/bne
);
    // operation codes (must match control.v)
    localparam ALU_ADD = 3'b000;
    localparam ALU_SUB = 3'b001;
    localparam ALU_AND = 3'b010;
    localparam ALU_OR  = 3'b011;
    localparam ALU_SLT = 3'b100;   // set less than (signed compare)

    always @(*) begin
        case (alu_ctrl)
            ALU_ADD: result = a + b;
            ALU_SUB: result = a - b;
            ALU_AND: result = a & b;
            ALU_OR : result = a | b;
            ALU_SLT: result = ($signed(a) < $signed(b)) ? 32'd1 : 32'd0;
            default: result = 32'd0;
        endcase
    end

    assign zero = (result == 32'd0);
endmodule
