import subprocess
import os
import shutil

NUM_ITERATIONS = 50
FAIL_DIR = "failures"

if not os.path.exists(FAIL_DIR):
    os.makedirs(FAIL_DIR)

success_count = 0
failure_count = 0

print(f"Starting {NUM_ITERATIONS} iterations of APX compiler fuzzing...")

for i in range(NUM_ITERATIONS):
    # Suppress output to keep terminal clean
    # The fuzzer now generates a temporary C file, which is then passed to the analyzer.
    # We'll use a consistent name for this temporary file within each iteration.
    test_c = "fuzz_test.c" # This file will be overwritten in each iteration by csmith_driver.py

    fuzz_res = subprocess.run(["python3", "src/apx_fuzzer/csmith_driver.py", test_c], capture_output=True)
    if fuzz_res.returncode != 0:
        print(f"Error generating CSmith fuzzing file at iteration {i+1}")
        # Optionally save the error output if needed
        # with open(os.path.join(FAIL_DIR, f"fuzz_error_{i+1}.log"), "wb") as f:
        #     f.write(fuzz_res.stderr)
        continue

    res = subprocess.run(["python3", "src/apx_analyzer/objdump_parser.py", test_c], capture_output=True, text=True)
    
    if "Success:" in res.stdout:
        success_count += 1
    else:
        failure_count += 1
        print(f"  -> Failure detected on iteration {i+1}!")
        shutil.copy("fuzz_test.c", os.path.join(FAIL_DIR, f"fail_{i+1}.c"))
        shutil.copy("fuzz_test.asm", os.path.join(FAIL_DIR, f"fail_{i+1}.asm"))

print(f"\n--- FUZZING COMPLETE ---")
print(f"Total Iterations: {NUM_ITERATIONS}")
print(f"APX Generation Success Rate: {success_count}/{NUM_ITERATIONS} ({(success_count/NUM_ITERATIONS)*100:.1f}%)")
print(f"APX Generation Failure Rate: {failure_count}/{NUM_ITERATIONS} ({(failure_count/NUM_ITERATIONS)*100:.1f}%)")

if failure_count > 0:
    print(f"Saved failure cases in {FAIL_DIR}/ directory for further manual analysis.")
