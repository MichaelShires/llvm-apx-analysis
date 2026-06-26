# APX Tester Master Makefile

.PHONY: all clean dependencies ui plugins csmith test

all: dependencies csmith plugins ui

dependencies:
	@echo "====== Installing Python Dependencies ======"
	pip3 install torch numpy z3-solver angr claripy

csmith:
	@echo "====== Fetching and Building CSmith ======"
	@if [ ! -d "third_party/csmith" ]; then \
		mkdir -p third_party; \
		git clone https://github.com/csmith-project/csmith.git third_party/csmith; \
		cd third_party/csmith && cmake . && make; \
	fi

plugins:
	@echo "====== Compiling LLVM Out-Of-Tree C++ Plugins ======"
	@if [ -d "plugins/llvm_pass" ]; then \
		mkdir -p plugins/llvm_pass/build; \
		cd plugins/llvm_pass/build && cmake .. && make; \
	fi

ui:
	@echo "====== Compiling Native macOS SwiftUI Dashboard ======"
	xcrun swiftc -parse-as-library ApxUI/APXTesterUI.swift -o ApxUI/APXTesterUI
	mkdir -p APXTester.app/Contents/MacOS
	mv ApxUI/APXTesterUI APXTester.app/Contents/MacOS/APXTester

clean:
	@echo "====== Scrubbing Research Fuzzing Debris ======"
	rm -rf __pycache__ src/apx_fuzzer/__pycache__ src/apx_analyzer/__pycache__ src/apx_execution/__pycache__
	rm -f *.o *.asm fuzz_test*.c synth_pressure.c jit_fuzz.js
	rm -rf APXTester.app
	rm -f ApxUI/APXTesterUI
	rm -rf plugins/llvm_pass/build/

test:
	@echo "====== Running APX Formal Verification Test Suite ======"
	python3 -m unittest discover tests/
