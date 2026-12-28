# Référence indépendante (oracle Python) pour l'exo correspondant : ref(entrees) -> lignes attendues.
def _ints(e):
    return [int(v) for v in e if v.strip() != ""]

def ref(e):
    v=_ints(e); n=v[0]; L=v[1:1+n]; R=[]
    for a in L:
        if a not in R: R.append(a)
    return [str(R), str(len(R))]
