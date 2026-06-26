import subprocess
import os
import sys

def build_docker():
    print("Building Intel PIN testing environment Docker container...")
    try:
        subprocess.run(["docker", "build", "-t", "apx_taint_env", "."], check=True)
    except subprocess.CalledProcessError:
        print("Docker build failed! Is Docker desktop running?")
        sys.exit(1)

def run_taint_test(binary_path):
    print(f"Mounting {binary_path} to isolate environment and executing PIN framework...")
    # Mounts the current directory into /payload
    # Executes the newly compiled apx_taint.so against the target binary
    cmd = [
        "docker", "run", "--rm", 
        "-v", f"{os.path.abspath(os.getcwd())}:/payload",
        "apx_taint_env",
        "/workspace/pin_root/pin", "-t", "/workspace/pin_root/source/tools/MyPinTool/obj-intel64/apx_taint.so",
        "--", f"/payload/{os.path.basename(binary_path)}"
    ]
    
    res = subprocess.run(cmd)
    if res.returncode == 0:
        print("Taint tracking executed successfully. Displaying taint_tracking.log:")
        if os.path.exists("taint_tracking.log"):
            with open("taint_tracking.log", "r") as f:
                print(f.read())
        else:
            print("No taint interactions recorded (EGPRs untouched).")
    else:
        print(f"PIN execution failed. Ensure the binary {binary_path} is an x86-64 ELF executable.")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 taint_eval.py <compiled_binary>")
        sys.exit(1)
        
    build_docker()
    run_taint_test(sys.argv[1])
