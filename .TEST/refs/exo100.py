# Référence indépendante (oracle Python) pour l'exo correspondant : ref(entrees) -> lignes attendues.
def _ints(e):
    return [int(v) for v in e if v.strip() != ""]

def ref(e):
    v=_ints(e); k=v[0]; n=v[1]; L=v[2:2+n]
    k%=n
    return [str(L[k:]+L[:k])]
