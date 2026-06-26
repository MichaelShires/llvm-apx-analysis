def generate_ndd(func_name="ndd_test", op="&", post_op="^"):
    return f"""
int {func_name}(int a, int b) {{
    int c = a {op} b;
    return c {post_op} a {post_op} b;
}}
"""

def generate_ccmp(func_name="ccmp_test"):
    return f"""
int {func_name}(int a, int b, int c, int d) {{
    if (a == b && c > d) {{
        return 1;
    }}
    return 0;
}}
"""

def generate_push2_pop2(func_name="push2_pop2_test"):
    return f"""
void external_call(int* p);
int {func_name}(int a, int b, int* p) {{
    int v1 = a * 13;
    int v2 = b * 17;
    int v3 = a + b;
    external_call(p);
    return v1 + v2 + v3;
}}
"""

def generate_egpr(func_name="egpr_test", num_vars=20):
    lines = []
    lines.append(f"int {func_name}(int* inputs) {{")
    for i in range(num_vars):
        lines.append(f"    int v_{i} = inputs[{i}];")
    
    # Interleave operations so variables stay alive
    for i in range(num_vars - 1):
        lines.append(f"    v_{i} += v_{i+1} * 3;")
        
    lines.append("    int total = 0;")
    for i in range(num_vars):
        lines.append(f"    total ^= v_{i};")
        
    lines.append("    return total;")
    lines.append("}")
    return "\n".join(lines)

def generate_jmpabs(func_name="jmpabs_test"):
    # JMPABS allows jumping to absolute 64-bit addresses.
    # Usually hard to force via C, but a function pointer cast to a large 64-bit const might work.
    return f"""
int {func_name}(long long addr, int arg) {{
    // We cast a literal constant to a function pointer to force JMPABS
    int (*fn_ptr)(int) = (int (*)(int))(0x123456789ABCDEF0ULL);
    return fn_ptr(arg);
}}
"""
