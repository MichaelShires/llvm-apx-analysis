import os
import re
import subprocess
import sys

CSMITH_BIN = "third_party/csmith/src/csmith"
OUTPUT_C = sys.argv[1] if len(sys.argv) > 1 else "fuzz_test.c"

ARCHETYPES = """
// --- INJECTED ARCHETYPES ---
volatile int apx_in1 = 0xAA;
volatile int apx_in2 = 0x55;
volatile int apx_in3 = 0x01;
volatile int apx_in4 = 0x02;
volatile int apx_out = 0;

void external_apx_call(int* p); // Dummy for push2/pop2

static __attribute__((always_inline)) int ndd_and_test(int a, int b) {
    int c = a & b;
    return c ^ a ^ b;
}

static __attribute__((always_inline)) int ccmp_test_fn(int a, int b, int c, int d) {
    if (a == b && c > d) {
        return 1;
    }
    return 0;
}

static __attribute__((always_inline)) int push2_pop2_test(int a, int b, int* p) {
    int v1 = a * 13;
    int v2 = b * 17;
    int v3 = a + b;
    
    external_apx_call(p); // This call forces v1, v2, v3 into callee-saved registers
    
    return v1 + v2 + v3;
}
// ---------------------------
"""

CALL_SNIPPETS = """
    // --- INJECTED CALLS ---
    {
        int t1 = apx_in1; int t2 = apx_in2; int t3 = apx_in3; int t4 = apx_in4;
        apx_out = ndd_and_test(t1, t2);
        apx_out = ccmp_test_fn(t1, t2, t3, t4);
        int val = 0;
        apx_out = push2_pop2_test(t1, t2, &val);
    }
    // ----------------------
"""

def generate_csmith():
    # Use standard options but disable some features that make parsing too awful or compilation break frequently
    cmd = [CSMITH_BIN, "-o", OUTPUT_C]
    subprocess.run(cmd, check=True)

def inject():
    with open(OUTPUT_C, "r") as f:
        code = f.read()

    # 1. Inject definitions after CSmith includes
    # CSmith usually puts includes at the top. Let's find: /* --- GLOBAL VARIABLES --- */
    global_marker = "/* --- GLOBAL VARIABLES --- */"
    if global_marker in code:
        code = code.replace(global_marker, ARCHETYPES + "\n" + global_marker)
    else:
        print("Could not find global variables marker to inject definitions.")
        sys.exit(1)

    # 2. Inject calls.
    # A good place to inject calls to test complex register pressure is inside a generated function, preferably near a loop.
    # CSmith generates `int main (void)` (sometimes with different spacing). Let's inject at the start of func_1.
    # func_1 is always generated and usually contains the most complex logic.
    func_marker = re.search(r'([a-zA-Z0-9_]+)\s+func_1\s*\(void\)\s*\{', code)
    if not func_marker:
        print("Could not find func_1 to inject calls.")
        sys.exit(1)
    
    # We want to inject right after the first block of variable declarations in func_1.
    # Let's just find the first `for` loop in func_1, or if not found, just inject anywhere inside func_1.
    # A simple but effective regex strategy: inject right before the first `for (` inside the file, 
    # as CSmith puts lots of logic there. But let's just inject after the first `{` of func_1, skipping local var decls.
    
    # A brute force way: inject at every `for (` to ensure it happens deep inside loops.
    # But that might explode the binary size or cause issues if variables aren't declared.
    # Let's inject the block right before the first `transparent_crc` call in main, as that's guaranteed to happen.
    
    crc_marker = "    transparent_crc(g_2,"
    if crc_marker in code:
        code = code.replace(crc_marker, CALL_SNIPPETS + "\n" + crc_marker, 1) # Only first replace
    else:
        # Fallback: inject before return 0; in main
        code = code.replace("    return 0;", CALL_SNIPPETS + "\n    return 0;", 1)

    # Add a dummy implementation for external_apx_call at the very end
    dummy_impl = "\nvoid external_apx_call(int* p) { *p = 1; }\n"
    code += dummy_impl

    with open(OUTPUT_C, "w") as f:
        f.write(code)
    print("Injection complete.")

if __name__ == "__main__":
    generate_csmith()
    inject()
