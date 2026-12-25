# Référence indépendante (oracle Python) : ref(entrees) -> lignes attendues.
import math
from decimal import Decimal, ROUND_HALF_UP

def fmt(v):
    if isinstance(v, bool): return "VRAI" if v else "FAUX"
    if isinstance(v, float):
        v = float(f"{v:.12g}")
        if v == 0: v = 0.0
        elif abs(v) >= 1e16: return f"{v:_.0f}"
        elif abs(v) < 1e-4: return f"{v:.15f}".rstrip("0")
    return f"{v:_}"

def arrondi(x):
    return int(Decimal(str(x)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

def ref(e):
    a, b = int(e[0]), int(e[1])
    if b < 0 or b > 10: return ["Exposant invalide // Invalid exponent"]
    def premier(n):
        return n >= 2 and all(n % d for d in range(2, int(n ** 0.5) + 1))
    ppcm = 0 if a == 0 or b == 0 else abs(a * b) // math.gcd(a, b)
    return [fmt(abs(a - b)), fmt(min(a, b)), fmt(max(a, b)), fmt((a > 0) - (a < 0)), fmt(a ** b), fmt(math.gcd(a, b)),
            fmt(ppcm), fmt(premier(a)), fmt(math.sqrt(abs(a))), fmt(math.sqrt(abs(b)))]
