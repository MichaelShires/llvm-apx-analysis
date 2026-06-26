import subprocess
import os
import shutil
import concurrent.futures
import multiprocessing
import uuid
import time

NUM_ITERATIONS = 10000  # Scaling up for M1 Max
FAIL_DIR = "failures"
TMP_DIR = "parallel_tmp"

if not os.path.exists(FAIL_DIR):
    os.makedirs(FAIL_DIR)
if not os.path.exists(TMP_DIR):
    os.makedirs(TMP_DIR)

def process_fuzz_iteration(i):
    # Give every parallel worker a totally unique file UUID to prevent I/O race conditions
    unique_id = str(uuid.uuid4())[:8]
    test_c = os.path.join(TMP_DIR, f"fuzz_test_{unique_id}.c")
    test_asm = os.path.join(TMP_DIR, f"fuzz_test_{unique_id}.asm")
    test_o = os.path.join(TMP_DIR, f"fuzz_test_{unique_id}.o")

    # 1. Run fuzzer & injection into unique file
    fuzz_res = subprocess.run(["python3", "src/apx_fuzzer/csmith_driver.py", test_c], capture_output=True)
    if fuzz_res.returncode != 0:
        return (False, test_c, test_asm, "Fuzzer Crash")

    # 2. Compile & Evaluate silently
    res = subprocess.run(["python3", "src/apx_analyzer/objdump_parser.py", test_c], capture_output=True, text=True)
    
    # 3. Clean up generic objects to prevent SSD thrashing
    if os.path.exists(test_o): os.remove(test_o)
    
    if "Success:" in res.stdout:
        # We can clean up the source code natively upon success to save disk space
        if os.path.exists(test_c): os.remove(test_c)
        if os.path.exists(test_asm): os.remove(test_asm)
        return (True, test_c, test_asm, None)
        
    return (False, test_c, test_asm, "APX Generation Failure")

def run_parallel_fuzzer():
    # Use max logical cores of the M1 Max chip
    cores = multiprocessing.cpu_count()
    print(f"--- M1 MAX HYPER-SCALING ACTIVATED ---")
    print(f"Spawning {cores} asynchronous fuzzing compilation pools for {NUM_ITERATIONS} iterations...")

    start_time = time.time()
    success_count = 0
    failure_count = 0
    
    with concurrent.futures.ProcessPoolExecutor(max_workers=cores) as executor:
        # Submit all tasks
        futures = [executor.submit(process_fuzz_iteration, i) for i in range(NUM_ITERATIONS)]
        
        for future in concurrent.futures.as_completed(futures):
            success, test_c, test_asm, err = future.result()
            
            if success:
                success_count += 1
            else:
                failure_count += 1
                # Copy artifacts for bisection testing cleanly
                if os.path.exists(test_c):
                    safe_name = f"fail_{failure_count}.c"
                    shutil.move(test_c, os.path.join(FAIL_DIR, safe_name))
                if os.path.exists(test_asm):
                    safe_name = f"fail_{failure_count}.asm"
                    shutil.move(test_asm, os.path.join(FAIL_DIR, safe_name))
            
            # Print a neat progress bar indicator
            completed = success_count + failure_count
            if completed % 100 == 0:
                print(f"[{completed}/{NUM_ITERATIONS}] Evaluated... (Success rate: {(success_count/completed)*100:.1f}%)")

    elapsed = time.time() - start_time
    print(f"\n--- MASSIVE PARALLEL FUZZING COMPLETE ---")
    print(f"Time Elapsed: {elapsed:.2f} seconds")
    print(f"Throughput: {NUM_ITERATIONS/elapsed:.2f} compiles per second!")
    print(f"APX Assignment Successes: {success_count}")
    print(f"APX Assignment Failures: {failure_count}")

if __name__ == "__main__":
    run_parallel_fuzzer()
