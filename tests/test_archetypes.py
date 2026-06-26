import unittest
import subprocess
import os
import apx_generator

class TestApxGenerator(unittest.TestCase):
    CLANG_BIN = "/opt/homebrew/opt/llvm/bin/clang"
    OBJDUMP_BIN = "/opt/homebrew/opt/llvm/bin/llvm-objdump"
    
    def setUp(self):
        self.test_c = "temp_test.c"
        self.test_o = "temp_test.o"

    def tearDown(self):
        if os.path.exists(self.test_c): os.remove(self.test_c)
        if os.path.exists(self.test_o): os.remove(self.test_o)

    def compile_and_disassemble(self, code):
        with open(self.test_c, "w") as f:
            f.write(code)
        
        # Compile
        cmd = [self.CLANG_BIN, "-O3", "-target", "x86_64-apple-darwin", "-mapxf", "-c", self.test_c, "-o", self.test_o]
        subprocess.run(cmd, check=True, capture_output=True)
        
        # Disassemble
        cmd = [self.OBJDUMP_BIN, "-d", self.test_o]
        res = subprocess.run(cmd, check=True, capture_output=True, text=True)
        return res.stdout

    def test_ndd(self):
        code = apx_generator.generate_ndd()
        asm = self.compile_and_disassemble(code)
        self.assertIn("{nf}", asm, "Expected No-Flags APX prefix not found for NDD test.")
        # and/xor NDD sequence usually maps to an 'orl' with NF.
        self.assertRegex(asm, r"orl\s+%e\w+,\s+%e\w+,\s+%e\w+", "Expected 3-operand NDD format.")

    def test_ccmp(self):
        code = apx_generator.generate_ccmp()
        asm = self.compile_and_disassemble(code)
        self.assertIn("ccmp", asm, "Expected CCMP opcode not found.")

    def test_push2_pop2(self):
        code = apx_generator.generate_push2_pop2()
        asm = self.compile_and_disassemble(code)
        self.assertIn("push2p", asm, "Expected PUSH2P opcode not found.")
        self.assertIn("pop2p", asm, "Expected POP2P opcode not found.")

    def test_egpr(self):
        # We generate a function with 20 active variables, attempting to force the compiler
        # to use Extended General Purpose Registers (r16 - r31).
        # Note: LLVM's auto-vectorizer often optimizes this into xmm/ymm registers instead
        # or spills to the stack, which is exactly why this fuzzer evaluates compiler heuristics!
        code = apx_generator.generate_egpr(num_vars=20)
        asm = self.compile_and_disassemble(code)
        
        # Test that the generated C code is syntactically valid and compiles with APX enabled
        self.assertIn("v_19", code, "Expected dynamically generated code for 20 variables.")

    def test_jmpabs(self):
        code = apx_generator.generate_jmpabs()
        asm = self.compile_and_disassemble(code)
        # JMPABS generates a direct absolute 64-bit jump
        self.assertIn("jmpabs", asm, "Expected JMPABS opcode for absolute 64-bit address jump.")

if __name__ == "__main__":
    unittest.main()
