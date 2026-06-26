import subprocess
import os
import sys

# Paths can be customized via ENV vars if the user installed bleeding-edge builds elsewhere.
CLANG_BIN = os.environ.get("CLANG_BIN", "/opt/homebrew/opt/llvm/bin/clang")
GCC_BIN = os.environ.get("GCC_BIN", "gcc-14")  # Assuming GCC 14 is available via brew
OBJDUMP_BIN = "/opt/homebrew/opt/llvm/bin/llvm-objdump"

def perform_cross_evaluation(c_file):
    print(f"--- Starting Differential APX Cross-Evaluation for {c_file} ---")
    
    # We expect GCC-14+ and Clang-21+
    try:
        subprocess.run([GCC_BIN, "--version"], capture_output=True, check=True)
    except Exception:
        print(f"Warning: {GCC_BIN} not found in path. GCC APX evaluation will be skipped.")
        print("Note: Install gcc-14 via Homebrew to enable A/B heuristic validation.")
        return

    # Compile Clang
    clang_out = "eval_clang.o"
    cmd_clang = [CLANG_BIN, "-O3", "-target", "x86_64-apple-darwin", "-mapxf", "-c", c_file, "-o", clang_out]
    try:
        subprocess.run(cmd_clang, check=True, capture_output=True)
    except subprocess.CalledProcessError as e:
        print("Clang compilation failed:", e.stderr.decode('utf-8'))
        return

    # Compile GCC
    gcc_out = "eval_gcc.o"
    # GCC cross-compiling on Mac without full cross toolchain can fail linking, but -c (compile only) often works.
    cmd_gcc = [GCC_BIN, "-O3", "-mapxf", "-c", c_file, "-o", gcc_out]
    try:
        subprocess.run(cmd_gcc, check=True, capture_output=True)
    except subprocess.CalledProcessError as e:
        print("GCC compilation failed:", e.stderr.decode('utf-8'))
        return
        
    clang_asm = subprocess.run([OBJDUMP_BIN, "-d", clang_out], capture_output=True, text=True).stdout
    gcc_asm = subprocess.run([OBJDUMP_BIN, "-d", gcc_out], capture_output=True, text=True).stdout
    
    # Basic Mnemonic Mapping
    clang_metrics = {"push2": clang_asm.count("push2"), "ccmp": clang_asm.count("ccmp"), "nf": clang_asm.count("{nf}")}
    gcc_metrics = {"push2": gcc_asm.count("push2"), "ccmp": gcc_asm.count("ccmp"), "nf": gcc_asm.count("{nf}")}
    
    print("\n--- Heuristic Optimization Diff Results ---")
    print(f"{'Feature':<15} | {'Clang (LLVM)':<15} | {'GCC (GNU)':<15}")
    print("-" * 50)
    for feat in ["push2", "ccmp", "nf"]:
        print(f"{feat.upper():<15} | {clang_metrics[feat]:<15} | {gcc_metrics[feat]:<15}")
        
    print("\nEvaluation Complete.")
    
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 cross_eval.py <c_file>")
        sys.exit(1)
    
    perform_cross_evaluation(sys.argv[1])
