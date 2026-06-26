// Simulated LLVM X86InstrAPX.td
// This represents the compiler's internal hardware truths.

class X86Inst<string mnemonic, bool has_nf=0> {
    string Mnemonic = mnemonic;
    bool HasNoFlags = has_nf;
}

// Legacy Addition: Mutates EFLAGS
def ADD64rr : X86Inst<"add", 0> {
    let Defs = ["EFLAGS"];
    let Uses = [];
}

// APX Addition: No EFLAGS mutation
def ADD64rr_NF : X86Inst<"add", 1> {
    let Defs = [];
    let Uses = [];
}
