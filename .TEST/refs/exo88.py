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
    n = int(e[0])
    if n < 0 or n > 20: return ["n invalide // Invalid n"]
    premier = n >= 2 and all(n % d for d in range(2, int(n ** 0.5) + 1))
    return [fmt(math.factorial(n)), fmt(premier), fmt(math.gcd(math.factorial(n), 100))]
