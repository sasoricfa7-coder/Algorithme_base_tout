# Référence indépendante (oracle Python) pour l'exo correspondant : ref(entrees) -> lignes attendues.
def _ints(e):
    return [int(v) for v in e if v.strip() != ""]

def ref(e):
    v=_ints(e); na,nb=v[0],v[1]; a=v[2:2+na]; b=v[2+na:2+na+nb]
    return [str(a), str(b), str(sorted(a+b))]
