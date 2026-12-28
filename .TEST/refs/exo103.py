# Référence indépendante (oracle Python) pour l'exo correspondant : ref(entrees) -> lignes attendues.
def _ints(e):
    return [int(v) for v in e if v.strip() != ""]

def ref(e):
    v=[float(a) for a in e if a.strip()!=""]; n=int(v[0]); L=v[1:1+n]
    m=sum(L)/n
    return [str(m), str([a-m for a in L])]
