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
    ph = e[0]; p = ph.strip()
    return [fmt(len(p)), p.upper(), p.lower(), p[::-1], "".join(c for c in ph if not c.isspace()), fmt(ph.count("o")),
            fmt(p.find("Monde")), fmt(p.startswith("Bon")), fmt(p.endswith("de")), p.replace("o", "0")]
