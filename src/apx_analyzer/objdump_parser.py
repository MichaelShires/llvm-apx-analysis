import subprocess
import os
import sys

CLANG_BIN = "/opt/homebrew/opt/llvm/bin/clang"
OBJDUMP_BIN = "/opt/homebrew/opt/llvm/bin/llvm-objdump"
INPUT_C = sys.argv[1] if len(sys.argv) > 1 else "fuzz_test.c"
base = INPUT_C.replace('.c', '')
OUTPUT_O = f"{base}.o"
OUTPUT_ASM = f"{base}.asm"
INC_PATH = "third_party/csmith/runtime"

def compile_code():
    cmd = [
        CLANG_BIN, "-O3", f"-I{INC_PATH}",
        "-target", "x86_64-apple-darwin", "-mapxf",
        "-c", INPUT_C, "-o", OUTPUT_O
    ]
    try:
        subprocess.run(cmd, check=True, capture_output=True)
    except subprocess.CalledProcessError as e:
        print(f"Compilation failed:\n{e.stderr.decode('utf-8')}")
        return False
    return True

def disassemble():
    cmd = [OBJDUMP_BIN, "-d", OUTPUT_O]
    try:
        res = subprocess.run(cmd, check=True, capture_output=True)
        with open(OUTPUT_ASM, "wb") as f:
            f.write(res.stdout)
    except subprocess.CalledProcessError as e:
        print(f"Disassembly failed:\n{e.stderr.decode('utf-8')}")
        return False
    return True

def analyze():
    # We want to check if the compiler emitted specific APX constructs:
    # 1. PUSH2 / POP2 (e.g. push2p, pop2p)
    # 2. CCMP (e.g. ccmpel)
    # 3. NDD / NF (e.g. {nf} <opcode> or just NDD <opcode> where src1, src2, dest diff)
    
    with open(OUTPUT_ASM, "r") as f:
        asm = f.read()

    metrics = {
        "push2_pop2": 0,
        "ccmp": 0,
        "nf_flag": 0
    }

    for line in asm.split('\n'):
        if "push2p" in line or "pop2p" in line:
            metrics["push2_pop2"] += 1
        if "ccmp" in line:
            metrics["ccmp"] += 1
        if "{nf}" in line:
            metrics["nf_flag"] += 1

    print("--- APX Usage Metrics ---")
    print(f"PUSH2/POP2 usages: {metrics['push2_pop2']}")
    print(f"CCMP usages:       {metrics['ccmp']}")
    print(f"No-Flags usages:   {metrics['nf_flag']}")
    
    # Ideally, we want to know if *our specific archetype calls* generated them, 
    # but since we used `always_inline`, they are inlined into func_1 or main.
    # The pure occurrence count tells us if the compiler successfully leveraged APX in a bloated function context!
    
    if metrics["ccmp"] > 0 and metrics["push2_pop2"] > 0 and metrics["nf_flag"] > 0:
        print("Success: All target APX constructs were generated in the complex context.")
        return True
    else:
        print("Failure: Missing some targeted APX features. The compiler may have failed to optimize or used alternative instruction paths due to context.")
        return False

if __name__ == "__main__":
    if not os.path.exists(INPUT_C):
        print(f"{INPUT_C} not found. Did you run fuzzer.py?")
        sys.exit(1)
        
    if not compile_code():
        sys.exit(1)
        
    if not disassemble():
        sys.exit(1)
        
    analyze()
