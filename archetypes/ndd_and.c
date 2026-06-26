// Target APX instruction: NDD (e.g. `and r1, r2, r3`)
// We use a bitwise AND to avoid LEA (which handles addition without overwriting).
// We return a result that uses a, b, and c to ensure 'a' and 'b' remain live during the AND.
int ndd_and(int a, int b) {
    int c = a & b;
    return c ^ a ^ b;
}
