import sys
import os
import subprocess

def generate_js_payload():
    """
    Generates pathological JavaScript mathematics designed to spike
    the JIT Compiler's register pressure constraints.
    """
    code = """
    function compute_liveness_spike() {
        let v0 = 0, v1 = 1, v2 = 2, v3 = 3, v4 = 4;
        let v5 = 5, v6 = 6, v7 = 7, v8 = 8, v9 = 9;
        let v10 = 10, v11 = 11, v12 = 12, v13 = 13, v14 = 14;
        
        for(let i = 0; i < 10000; i++) {
            v0 += (v1 * 3) ^ v2;
            v3 -= (v4 + v5) | v6;
            v7 = (v8 << 2) ^ v9;
            v10 -= v11 * v12;
            v13 += v14 ^ v0;
        }
        
        return v0 ^ v3 ^ v7 ^ v10 ^ v13;
    }
    console.log(compute_liveness_spike());
    """
    with open("jit_fuzz.js", "w") as f:
        f.write(code)

def evaluate_v8(d8_binary_path):
    print(">>> Executing JavaScript Payload against Google V8 (Turbofan)...")
    # Using the special V8 d8 flag --print-opt-code ensures Turbofan
    # spits out the actual x86-64 machine code it JIT-compiled on the fly.
    cmd = [d8_binary_path, "--print-opt-code", "jit_fuzz.js"]
    
    try:
        res = subprocess.run(cmd, capture_output=True, text=True)
        # Parse the dumped assembly to see if V8 emitted `push2` or `%r16` EGPRs
        apx_count = res.stdout.count("r16") + res.stdout.count("push2")
        print(f"JIT Compilation Dump Complete. Occurrences of APX encodings: {apx_count}")
    except FileNotFoundError:
        print(f"Error: Could not locate V8 d8 binary at {d8_binary_path}.")
        print("Compile V8 from scratch globally to test JIT optimization!")

if __name__ == "__main__":
    v8_path = "/usr/local/bin/d8"
    if len(sys.argv) > 1:
        v8_path = sys.argv[1]
    
    generate_js_payload()
    evaluate_v8(v8_path)
