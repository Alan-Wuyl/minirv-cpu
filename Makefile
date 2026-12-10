#   make test            run all programs (RTL vs Python golden model)
#   make lint            verilator lint on the RTL
#   make wave PROG=sum   dump build/minirv.vcd for one program and draw docs/wave_$(PROG).png
#   make mutate          inject small bugs and check the tests catch them
#   make clean
PROG ?= sum
RTL  := $(wildcard rtl/*.v) tb/tb_minirv.v

test:
	python3 tools/run_tests.py

lint:
	verilator --lint-only -Wall -Wno-UNUSEDSIGNAL -Irtl rtl/minirv_top.v --top-module minirv_top

wave:
	mkdir -p build
	python3 tools/asm.py programs/$(PROG).s build/$(PROG).hex
	iverilog -g2005 -o build/simv $(RTL)
	cd build && vvp -n simv +PROG=$(PROG).hex +TRACE=$(PROG).trace +VCD
	-python3 tools/plot_wave.py build/minirv.vcd docs/wave_$(PROG).png
	@echo "or open it with: gtkwave build/minirv.vcd"

mutate:
	python3 tools/mutate.py

clean:
	rm -rf build

.PHONY: test lint wave mutate clean
