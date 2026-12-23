# Référence indépendante (oracle Python) pour l'exo correspondant : ref(entrees) -> lignes attendues.
def _ints(e):
    return [int(v) for v in e if v.strip() != ""]

def ref(e):
    v = _ints(e); n = v[0]; U = []
    for x in v[1:1 + n]:
        if x not in U: U.append(x)
    return [str(U), str(len(U))]
