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
    m = e[0]
    if len(m) < 6: return ["Mot trop court // Word too short"]
    return [fmt(ord(m[0])), "FAUX", m[:3], m[-3:], m[2:5], fmt("rit" in m), fmt(m.find("rit"))]
