`timescale 1ns/1ps
// minirv_top.v -- Top level: wires the modules into a single-cycle datapath.
// One instruction per clock: fetch -> decode -> execute -> memory -> write back
module minirv_top (
    input  wire clk,
    input  wire rst                      // active-high reset, PC goes to 0
);
    // ---------------- Fetch ----------------
    reg  [31:0] pc;
    wire [31:0] pc_next, pc_plus4, pc_target, instr;

    assign pc_plus4 = pc + 32'd4;

    always @(posedge clk) begin
        if (rst) pc <= 32'd0;
        else     pc <= pc_next;
    end

    imem u_imem (
        .addr  (pc),
        .instr (instr)
    );

    // ---------------- Decode ----------------
    wire [6:0] opcode   = instr[6:0];
    wire [4:0] rd       = instr[11:7];
    wire [2:0] funct3   = instr[14:12];
    wire [4:0] rs1      = instr[19:15];
    wire [4:0] rs2      = instr[24:20];
    wire       funct7_5 = instr[30];

    wire       reg_write, alu_src, mem_write, branch, branch_ne, jump;
    wire [1:0] result_src;
    wire [2:0] alu_ctrl, imm_sel;

    control u_control (
        .opcode     (opcode),
        .funct3     (funct3),
        .funct7_5   (funct7_5),
        .reg_write  (reg_write),
        .alu_src    (alu_src),
        .mem_write  (mem_write),
        .result_src (result_src),
        .branch     (branch),
        .branch_ne  (branch_ne),
        .jump       (jump),
        .alu_ctrl   (alu_ctrl),
        .imm_sel    (imm_sel)
    );

    wire [31:0] rs1_data, rs2_data, result, imm;

    regfile u_regfile (
        .clk (clk),
        .we  (reg_write),
        .rs1 (rs1),
        .rs2 (rs2),
        .rd  (rd),
        .wd  (result),
        .rd1 (rs1_data),
        .rd2 (rs2_data)
    );

    imm_gen u_imm_gen (
        .instr   (instr),
        .imm_sel (imm_sel),
        .imm     (imm)
    );

    // ---------------- Execute ----------------
    wire [31:0] alu_b = alu_src ? imm : rs2_data;
    wire [31:0] alu_result;
    wire        zero;

    alu u_alu (
        .a        (rs1_data),
        .b        (alu_b),
        .alu_ctrl (alu_ctrl),
        .result   (alu_result),
        .zero     (zero)
    );

    // beq is taken when zero == 1, bne when zero == 0
    wire branch_taken = branch & (zero ^ branch_ne);
    assign pc_target  = pc + imm;
    assign pc_next    = (branch_taken | jump) ? pc_target : pc_plus4;

    // ---------------- Memory ----------------
    wire [31:0] mem_rdata;

    dmem u_dmem (
        .clk  (clk),
        .we   (mem_write),
        .addr (alu_result),
        .wd   (rs2_data),
        .rd   (mem_rdata)
    );

    // ---------------- Write back ----------------
    assign result = (result_src == 2'd0) ? alu_result :
                    (result_src == 2'd1) ? mem_rdata  :
                    (result_src == 2'd2) ? pc_plus4   :
                                           imm;
endmodule
