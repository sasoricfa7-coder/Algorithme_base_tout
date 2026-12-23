# Référence indépendante (oracle Python) pour l'exo correspondant : ref(entrees) -> lignes attendues.
def _ints(e):
    return [int(v) for v in e if v.strip() != ""]

def ref(e):
    n = int(e[0]); r = [float(x) for x in e[1:1 + n]]; r[0] = 7.0
    s = 0.0
    for x in r: s += x
    return [str(r), str(s), str(s / n)]
