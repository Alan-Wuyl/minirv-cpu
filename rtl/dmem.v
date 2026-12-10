`timescale 1ns/1ps
// dmem.v -- Data memory: combinational read, write on posedge (word lw/sw only)
module dmem #(
    parameter DEPTH = 256
) (
    input  wire        clk,
    input  wire        we,
    input  wire [31:0] addr,
    input  wire [31:0] wd,
    output wire [31:0] rd
);
    reg [31:0] mem [0:DEPTH-1];
    integer i;
    initial for (i = 0; i < DEPTH; i = i + 1) mem[i] = 32'd0;

    always @(posedge clk) begin
        if (we) mem[addr[9:2]] <= wd;
    end
    assign rd = mem[addr[9:2]];
endmodule
