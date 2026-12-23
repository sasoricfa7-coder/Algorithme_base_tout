# Référence indépendante (oracle Python) pour l'exo correspondant : ref(entrees) -> lignes attendues.
def ref(e):
    m = [x for x in e if x != ""]
    L = sorted(m[:4]); c = m[4]
    sortie = []
    for mot in L:
        sortie.append(str(len(mot)))
        if mot:
            sortie.append(mot[0])
    return sortie + (["trouve", str(L.index(c))] if c in L else ["absent"])
