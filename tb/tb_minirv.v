// tb_minirv.v -- Testbench
// Drives clock/reset, runs the program, and logs every register write
// to a trace file so it can be compared with the Python golden model.
`timescale 1ns/1ps
module tb_minirv;
    reg clk = 1'b0;
    reg rst = 1'b1;

    minirv_top dut (
        .clk (clk),
        .rst (rst)
    );

    always #5 clk = ~clk;                // 10 ns period (100 MHz)

    // ---- simple performance counters ----
    integer cycles = 0, branches = 0, taken = 0;
    integer trace_fd;
    reg [1023:0] trace_file;
    integer max_cycles = 10000;

    localparam HALT = 32'h0000_006f;     // jal x0, 0 : jump to itself = halt (our convention)

    initial begin
        if (!$value$plusargs("TRACE=%s", trace_file)) trace_file = "trace_rtl.txt";
        trace_fd = $fopen(trace_file, "w");
        if ($test$plusargs("VCD")) begin
            $dumpfile("minirv.vcd");
            $dumpvars(0, tb_minirv);
        end
        repeat (2) @(posedge clk);
        #1 rst = 1'b0;
    end

    always @(posedge clk) begin
        if (!rst) begin
            if (dut.instr == HALT) begin
                $display("[PERF] cycles=%0d  branches=%0d  taken=%0d",
                         cycles, branches, taken);
                $fclose(trace_fd);
                $finish;
            end
            cycles = cycles + 1;
            if (dut.branch) begin
                branches = branches + 1;
                if (dut.branch_taken) taken = taken + 1;
            end
            // log the register write: PC  rd  value
            if (dut.reg_write && dut.rd != 5'd0)
                $fdisplay(trace_fd, "%08h x%0d %08h", dut.pc, dut.rd, dut.result);
            if (cycles >= max_cycles) begin
                $display("[TIMEOUT] program did not halt in %0d cycles", max_cycles);
                $fclose(trace_fd);
                $finish;
            end
        end
    end
endmodule
