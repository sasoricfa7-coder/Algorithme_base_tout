# Référence indépendante (oracle Python) pour l'exo correspondant : ref(entrees) -> lignes attendues.
def _ints(e):
    return [int(v) for v in e if v.strip() != ""]

def ref(e):
    v = _ints(e); na = v[0]; a = v[1:1 + na]; nb = v[1 + na]; b = v[2 + na:2 + na + nb]
    return [str(sorted(a + b))]
