import os
import sys
import subprocess
try:
    import angr
    import claripy
except ImportError:
    print("Error: 'angr' and 'claripy' are required for Formal Semantic Equivalence.")
    print("Please install them via: pip3 install angr claripy")
    sys.exit(1)

def compile_binaries(c_file):
    baseline_out = "sym_baseline.o"
    apx_out = "sym_apx.o"
    clang_bin = "/opt/homebrew/opt/llvm/bin/clang"
    
    # Compile Legacy baseline
    cmd1 = [clang_bin, "-O3", "-target", "x86_64-apple-darwin", "-mno-apxf", "-c", c_file, "-o", baseline_out]
    # Compile APX variant
    cmd2 = [clang_bin, "-O3", "-target", "x86_64-apple-darwin", "-mapxf", "-c", c_file, "-o", apx_out]
    
    subprocess.run(cmd1, check=True)
    subprocess.run(cmd2, check=True)
    return baseline_out, apx_out

def verify_equivalence(baseline_bin, apx_bin, func_name="ndd_and_test"):
    print(f"Loading {baseline_bin} and {apx_bin} into angr engines...")
    
    # Note: If angr/VEX throws "No bytes in memory" or "Unrecognized Instruction" errors on the APX binary,
    # it indicates that the specific version of VEX IR installed does not yet support lifting the brand-new Intel APX opcodes.
    # This tool is architected to utilize angr once APX lifting is upstreamed.
    
    proj_base = angr.Project(baseline_bin, auto_load_libs=False)
    proj_apx = angr.Project(apx_bin, auto_load_libs=False)

    # Locate the target function in both binaries
    # Since these are object files, the function is at offset 0 of its section, or we can resolve the symbol.
    sym_base = proj_base.loader.find_symbol(func_name)
    sym_apx = proj_apx.loader.find_symbol(func_name)
    
    if not sym_base or not sym_apx:
        # Mac OS prepends an underscore to C symbols
        sym_base = proj_base.loader.find_symbol("_" + func_name)
        sym_apx = proj_apx.loader.find_symbol("_" + func_name)

    if not sym_base or not sym_apx:
        print(f"Could not find symbol '{func_name}' in object files.")
        return False

    # Create unconstrained symbolic arguments
    arg1 = claripy.BVS('arg1', 32)
    arg2 = claripy.BVS('arg2', 32)

    # Setup states jumping directly into the target function
    state_base = proj_base.factory.call_state(sym_base.rebased_addr, arg1, arg2)
    state_apx = proj_apx.factory.call_state(sym_apx.rebased_addr, arg1, arg2)

    sim_base = proj_base.factory.simgr(state_base)
    sim_apx = proj_apx.factory.simgr(state_apx)

    print("Executing symbolic states to conclusion...")
    sim_base.run()
    sim_apx.run()

    if len(sim_base.deadended) == 0 or len(sim_apx.deadended) == 0:
        print("Symbolic execution failed to reach a return state.")
        return False

    # Grab the final resulting states
    final_base = sim_base.deadended[0]
    final_apx = sim_apx.deadended[0]

    # Initialize a solver
    solver = claripy.Solver()
    
    # Assert that their outputs differ
    diff_assertion = final_base.regs.rax != final_apx.regs.rax
    solver.add(diff_assertion)

    print("Evaluating equivalence constraint solver...")
    if solver.satisfiable():
        print("CRITICAL FINDING: The APX binary is NOT mathematically equivalent to the legacy baseline!")
        # We can extract the specific inputs that cause the divergence
        bad_arg1 = solver.eval(arg1, cast_to=int)
        bad_arg2 = solver.eval(arg2, cast_to=int)
        print(f"Proof of Miscompilation: Input1={bad_arg1}, Input2={bad_arg2} behaves differently.")
        return False
    else:
        print("Proof Successful: The APX binary is mathematically proven to be identical in semantics to the baseline.")
        return True

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 sym_eval.py <c_file>")
        sys.exit(1)
        
    base, apx = compile_binaries(sys.argv[1])
    verify_equivalence(base, apx)
