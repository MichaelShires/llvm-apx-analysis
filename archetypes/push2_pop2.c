// Target APX instruction: PUSH2/POP2
// We force the saving of multiple callee-saved registers by doing work across a function call.
void external_call(int* p);

int push2_pop2(int a, int b, int* p) {
    int v1 = a * 13;
    int v2 = b * 17;
    int v3 = a + b;
    
    external_call(p);
    
    return v1 + v2 + v3;
}
