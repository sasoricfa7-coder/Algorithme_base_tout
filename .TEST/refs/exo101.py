# Référence indépendante (oracle Python) pour l'exo correspondant : ref(entrees) -> lignes attendues.
def _ints(e):
    return [int(v) for v in e if v.strip() != ""]

def ref(e):
    n=int(e[0]); L=e[1:1+n]; m=e[1+n]
    return [str(L.count(m))]
