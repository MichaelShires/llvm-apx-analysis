import subprocess
import os
import sys

class PassBisector:
    CLANG_BIN = "/opt/homebrew/opt/llvm/bin/clang"

    def __init__(self, c_file, target_args=None):
        self.c_file = c_file
        self.target_args = target_args or ["-O3", "-Ithird_party/csmith/runtime", "-target", "x86_64-apple-darwin", "-mapxf"]
        self.diagnostics = []

    def run_passes(self):
        # We use -Rpass=.* and -Rpass-missed=.* to dump optimization remarks
        cmd = [self.CLANG_BIN] + self.target_args + [
            "-Rpass=.*", "-Rpass-missed=.*", 
            "-Rpass-analysis=.*",
            "-c", self.c_file, "-o", "bisect_temp.o"
        ]
        
        # Diagnostics print to stderr
        res = subprocess.run(cmd, capture_output=True, text=True)
        self.diagnostics = res.stderr.splitlines()
        self.compile_failed = res.returncode != 0
        
        if os.path.exists("bisect_temp.o"):
            os.remove("bisect_temp.o")

    def bisect_issue(self, grep_term="ndd_and_test"):
        # Filters diagnostics to find where decisions about our archetype were made
        relevant_remarks = []
        has_error = self.compile_failed
        for line in self.diagnostics:
             if grep_term in line or "inline" in line or "vectorize" in line or "spill" in line or "error:" in line.lower():
                 relevant_remarks.append(line)
             if "error:" in line.lower():
                 has_error = True
                 
        return relevant_remarks, has_error

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 bisect_pass.py <c_file_to_bisect>")
        sys.exit(1)
        
    bisector = PassBisector(sys.argv[1])
    bisector.run_passes()
    remarks, has_error = bisector.bisect_issue()
    
    print(f"=== Optimization Bisection for {sys.argv[1]} ===")
    if has_error:
        print("CRITICAL: This file failed to compile structurally! It is a syntactical/semantic failure, not an optimization drop.")
        print("Compiler output sample:")
        for r in remarks[:5]: print("  " + r)
    elif not remarks:
        print("No relevant optimization remarks found. The compiler may have silently dropped the pattern or folded it.")
    else:
        # Just print the first few interesting remarks
        for r in remarks[:20]:
            print(r)
        if len(remarks) > 20:
            print(f"... and {len(remarks)-20} more remarks.")
