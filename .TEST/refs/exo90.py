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
    if n < 2 or n > 30: return ["Taille invalide // Invalid size"]
    L = [int(v) for v in e[1:1 + n]]
    return [fmt(sum(L)), fmt(sum(L) / len(L)), "[" + ", ".join(fmt(v) for v in L[::-1]) + "]",
            "[" + ", ".join(fmt(v) for v in L[:2]) + "]", fmt(2 * len(L)), "[" + ", ".join(fmt(v) for v in L) + "]"]
