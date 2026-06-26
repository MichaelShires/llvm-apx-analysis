import glob

def analyze():
    files = glob.glob("failures/*.asm")
    
    missing_ccmp = 0
    missing_push2 = 0
    missing_nf = 0

    for fpath in files:
        with open(fpath, "r") as f:
            asm = f.read()
            
        has_ccmp = "ccmp" in asm
        has_push2 = "push2p" in asm or "pop2p" in asm
        has_nf = "{nf}" in asm
        
        if not has_ccmp: missing_ccmp += 1
        if not has_push2: missing_push2 += 1
        if not has_nf: missing_nf += 1

    print(f"Total failures analyzed: {len(files)}")
    print(f"Failed to emit CCMP in {missing_ccmp} cases")
    print(f"Failed to emit PUSH2/POP2 in {missing_push2} cases")
    print(f"Failed to emit No-Flags {{nf}} in {missing_nf} cases")

if __name__ == "__main__":
    analyze()
