#include "llvm/Pass.h"
#include "llvm/CodeGen/MachineFunctionPass.h"
#include "llvm/CodeGen/MachineFunction.h"
#include "llvm/CodeGen/MachineInstr.h"
#include "llvm/CodeGen/MachineRegisterInfo.h"
#include "llvm/CodeGen/TargetInstrInfo.h"
#include "llvm/CodeGen/TargetSubtargetInfo.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/IR/Function.h"

using namespace llvm;

namespace {
  struct ApxIntrospectionPass : public MachineFunctionPass {
    static char ID;
    ApxIntrospectionPass() : MachineFunctionPass(ID) {}

    bool runOnMachineFunction(MachineFunction &MF) override {
      errs() << "--- APX Introspection Pass Running on " << MF.getName() << " ---\n";

      const TargetInstrInfo *TII = MF.getSubtarget().getInstrInfo();
      const MachineRegisterInfo &MRI = MF.getRegInfo();

      int apx_count = 0;
      int leg_count = 0;

      for (auto &MBB : MF) {
        for (auto &MI : MBB) {
            StringRef opName = TII->getName(MI.getOpcode());
            
            // Heuristically check if this is an APX encoded instruction
            if (opName.contains("_NF") || opName.contains("PUSH2") || opName.contains("CCMP")) {
                apx_count++;
                
                // Inspect liveness heuristics for academic charting
                // e.g. How many virtual registers are currently active?
                int active_vregs = MRI.getNumVirtRegs();
                errs() << "[APX_RETAINED] Function: " << MF.getName() 
                       << " | Op: " << opName 
                       << " | VRegs: " << active_vregs << "\n";
            } else if (opName.contains("ADD") || opName.contains("SUB") || opName.contains("PUSH")) {
                leg_count++;
            }
        }
      }

      errs() << "Result -> APX: " << apx_count << " | Legacy: " << leg_count << "\n";
      return false; // We do not modify the MachineFunction
    }
    
    StringRef getPassName() const override {
        return "APX Introspection Hardware/Heuristic Analysis";
    }
  };
}

char ApxIntrospectionPass::ID = 0;

// Pass Registration to use dynamically via `opt -load` or `clang -fpass-plugin`
static RegisterPass<ApxIntrospectionPass> X("apx-introspect", "APX Introspection Pass", false, false);
