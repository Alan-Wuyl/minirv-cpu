`timescale 1ns/1ps
// regfile.v -- 32 x 32-bit register file (x0..x31)
// 2 combinational read ports, 1 write port on the rising clock edge.
// x0 is hardwired to zero.
module regfile (
    input  wire        clk,
    input  wire        we,         // write enable
    input  wire [4:0]  rs1,        // read address 1
    input  wire [4:0]  rs2,        // read address 2
    input  wire [4:0]  rd,         // write address
    input  wire [31:0] wd,         // write data
    output wire [31:0] rd1,        // read data 1
    output wire [31:0] rd2         // read data 2
);
    reg [31:0] regs [0:31];        // like regs = [0] * 32 in Python

    integer i;
    initial begin
        for (i = 0; i < 32; i = i + 1) regs[i] = 32'd0;
    end

    // write only on posedge, and never to x0
    always @(posedge clk) begin
        if (we && (rd != 5'd0))
            regs[rd] <= wd;
    end

    // read is combinational; reading x0 always gives 0
    assign rd1 = (rs1 == 5'd0) ? 32'd0 : regs[rs1];
    assign rd2 = (rs2 == 5'd0) ? 32'd0 : regs[rs2];
endmodule
