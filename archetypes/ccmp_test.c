// Target APX instruction: CCMP (e.g. `ccmp e, r1, r2`)
int ccmp_test(int a, int b, int c, int d) {
    if (a == b && c > d) {
        return 1;
    }
    return 0;
}
