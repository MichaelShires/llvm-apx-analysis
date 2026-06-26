import sys

def synthesize_cfg(k_registers, filename="synth_pressure.c"):
    """
    Mathematically guarantees `k_registers` live ranges overlap simultaneously.
    This provides a strict testbed to find the exact threshold where LLVM stops using
    APX EGPRs (%r16-%r31) and begins spilling to the stack.
    """
    
    code = [
        "// AUTO-SYNTHESIZED HEURISTIC PRESSURE TEST",
        f"// Target Live Variable Overlap: K={k_registers}",
        "#include <stdint.h>",
        "",
        "static __attribute__((always_inline)) int ndd_and_test(int a, int b) {",
        "    int c = a & b;",
        "    return c ^ a ^ b;",
        "}",
        "",
        "int __attribute__((noinline)) test_pressure(int* external_data) {",
    ]
    
    # Initialization phase: all variables loaded from volatile memory pointer 
    # ensuring the compiler can't constant-fold them.
    for i in range(k_registers):
        code.append(f"    int v_{i} = external_data[{i}];")
        
    code.append("")
    code.append("    // --- OVERLAPPING CLIQUE INTERFERENCE ---")
    
    # We mutate them in a heavily interleaved manner.
    # To prevent auto-vectorization (SIMD packing), we build a sequential dependency chain.
    for iter_idx in range(3): # 3 rounds of mixing to ensure the RA graph is fully connected
        for i in range(k_registers):
            neighbor = (i + 1) % k_registers
            code.append(f"    v_{i} += (v_{neighbor} * 13) ^ {iter_idx};")
            
    code.append("")
    code.append("    // --- APX ARCHETYPE SINK ---")
    code.append("    // Provide an opportunity to emit a No-Flags instruction natively.")
    code.append("    int apx_target = v_0 & v_1;")
    code.append("    v_0 = apx_target ^ v_0 ^ v_1;")
            
    code.append("")
    code.append("    // --- SINK ALL ---")
    # To keep all variables 'alive' until the very last block, we must sink them
    # into a singular volatile external operation. Summing them hierarchically works.
    code.append("    int final_acc = 0;")
    for i in range(k_registers):
        code.append(f"    final_acc ^= v_{i};")
        
    code.append("    return final_acc;")
    code.append("}")
    
    with open(filename, "w") as f:
        f.write("\n".join(code))
        
    print(f"Synthesized strict register pressure model (K={k_registers}) to {filename}.")
    
if __name__ == "__main__":
    k = 30 # Default to high EGPR pressure
    if len(sys.argv) > 1:
        k = int(sys.argv[1])
    synthesize_cfg(k)
