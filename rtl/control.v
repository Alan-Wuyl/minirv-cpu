`timescale 1ns/1ps
// control.v -- Main decoder
// Looks at opcode/funct3/funct7 and drives the control signals
// that steer the datapath for this cycle.
module control (
    input  wire [6:0] opcode,
    input  wire [2:0] funct3,
    input  wire       funct7_5,     // instr[30], tells add from sub
    output reg        reg_write,    // write the register file
    output reg        alu_src,      // ALU operand B: 0 = rs2, 1 = imm
    output reg        mem_write,    // write data memory (sw)
    output reg  [1:0] result_src,   // write-back: 0 ALU, 1 memory, 2 PC+4, 3 imm
    output reg        branch,       // beq/bne
    output reg        branch_ne,    // 1 = bne, 0 = beq
    output reg        jump,         // jal
    output reg  [2:0] alu_ctrl,
    output reg  [2:0] imm_sel
);
    // RV32I opcode
    localparam OP_R     = 7'b0110011;  // add sub and or slt
    localparam OP_I     = 7'b0010011;  // addi andi ori slti
    localparam OP_LOAD  = 7'b0000011;  // lw
    localparam OP_STORE = 7'b0100011;  // sw
    localparam OP_BRAN  = 7'b1100011;  // beq bne
    localparam OP_JAL   = 7'b1101111;  // jal
    localparam OP_LUI   = 7'b0110111;  // lui

    // funct3 -> ALU op (shared by R-type and I-type)
    reg [2:0] alu_from_funct3;
    always @(*) begin
        case (funct3)
            3'b000: alu_from_funct3 = 3'b000;  // add / addi (sub handled below)
            3'b111: alu_from_funct3 = 3'b010;  // and / andi
            3'b110: alu_from_funct3 = 3'b011;  // or  / ori
            3'b010: alu_from_funct3 = 3'b100;  // slt / slti
            default: alu_from_funct3 = 3'b000;
        endcase
    end

    always @(*) begin
        // defaults first, so every path assigns every signal (no latches)
        reg_write  = 1'b0;
        alu_src    = 1'b0;
        mem_write  = 1'b0;
        result_src = 2'd0;
        branch     = 1'b0;
        branch_ne  = 1'b0;
        jump       = 1'b0;
        alu_ctrl   = 3'b000;
        imm_sel    = 3'd0;

        case (opcode)
            OP_R: begin
                reg_write = 1'b1;
                alu_ctrl  = (funct3 == 3'b000 && funct7_5) ? 3'b001 : alu_from_funct3;
            end
            OP_I: begin
                reg_write = 1'b1;
                alu_src   = 1'b1;
                imm_sel   = 3'd0;               // I-type
                alu_ctrl  = alu_from_funct3;    // there is no subi
            end
            OP_LOAD: begin
                reg_write  = 1'b1;
                alu_src    = 1'b1;              // address = rs1 + imm
                result_src = 2'd1;              // load data
                imm_sel    = 3'd0;
            end
            OP_STORE: begin
                mem_write = 1'b1;
                alu_src   = 1'b1;
                imm_sel   = 3'd1;               // S-type
            end
            OP_BRAN: begin
                branch    = 1'b1;
                branch_ne = (funct3 == 3'b001); // 001 = bne, 000 = beq
                alu_ctrl  = 3'b001;             // compare by subtracting: rs1 - rs2 == 0 ?
                imm_sel   = 3'd2;               // B-type
            end
            OP_JAL: begin
                reg_write  = 1'b1;
                jump       = 1'b1;
                result_src = 2'd2;              // rd = PC + 4 (return address)
                imm_sel    = 3'd3;              // J-type
            end
            OP_LUI: begin
                reg_write  = 1'b1;
                result_src = 2'd3;              // rd = imm
                imm_sel    = 3'd4;              // U-type
            end
            default: ;                          // unknown instruction: do nothing
        endcase
    end
endmodule
