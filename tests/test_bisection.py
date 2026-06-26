import unittest
import os
import subprocess
from bisect_pass import PassBisector

class TestPassBisector(unittest.TestCase):
    def setUp(self):
        self.test_c = "bisect_test_temp.c"
        # We write a simple C file that should definitely inline `ndd_and_test`
        code = """
        static inline int ndd_and_test(int a, int b) {
            return (a & b) ^ a ^ b;
        }
        int main() {
            volatile int a = 1;
            volatile int b = 2;
            int c = ndd_and_test(a, b);
            return c;
        }
        """
        with open(self.test_c, "w") as f:
            f.write(code)

    def tearDown(self):
        if os.path.exists(self.test_c): os.remove(self.test_c)

    def test_run_passes_no_error(self):
        # The tool should successfully compile the C file without thinking it's a syntax error
        bisector = PassBisector(self.test_c)
        bisector.run_passes()
        remarks, has_error = bisector.bisect_issue(grep_term="ndd_and_test")
        
        self.assertFalse(has_error, "PassBisector inaccurately reported a compilation syntactical error.")
        
        # We expect at least one remark indicating that ndd_and_test was either 
        # considered for inlining, successfully inlined, or similar middle-end action.
        found_inline_remark = any("inline" in r.lower() or "ndd_and_test" in r for r in remarks)
        self.assertTrue(found_inline_remark, "Expected to capture an optimization remark regarding 'ndd_and_test' (e.g. inlining success/failure).")

if __name__ == "__main__":
    unittest.main()
