# EVANA - Bibliothèque native
# Copyright (C) 2026 SASORI
#
# Fonctions natives (chaînes, maths, listes, aléatoire).
# Types internes : "numerique" (entier | reel), "element" (tout), "liste" (homogène, sans taille), "rien" (None, instruction).

import math
import random
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Callable


class ErreurNative(Exception):
    """Erreur d'usage d'une fonction native (message bilingue)."""


@dataclass(frozen=True)
class Native:
    arguments: tuple[str, ...]        # types EVANA attendus
    retour: str                       # type EVANA rendu
    fonction: Callable[..., Any]      # la fonction Python


def leve_erreur(m: str = "") -> None:
    raise ErreurNative(m)


# ═══════════════════════════════════════════════════════════════════════════
#   HELPERS — CHAÎNES
# ═══════════════════════════════════════════════════════════════════════════

def _sous_chaine(s: str, debut: int, nb: int) -> str:
    if debut > len(s):
        leve_erreur(
            f"Le debut du decoupage depasse la chaine entière : longueur={len(s)} : vous voulez commencer a {debut}"
        )
    if debut + nb > len(s):
        leve_erreur(
            f"La longueur a extraire depasse la chaine entière: longueur={len(s)} : vous voulez commencer a {debut} et extraire {debut+nb} caractères"
        )
    if debut < 0:
        leve_erreur("Le debut de l'extraction doit être >= 0")
    if nb <= 0:
        leve_erreur("La longueur a extraire doit être > 0")
    return s[debut:debut + nb]


def _remplacer(s: str, ancien: str, nouveau: str) -> str:
    if ancien == nouveau:
        leve_erreur(
            "remplacer : le texte à remplacer et le nouveau texte sont identiques, l'opération est inutile // "
            "remplacer: the text to replace and the new text are identical, the operation is useless"
        )
    return s.replace(ancien, nouveau)


def _compter(s: str, motif: str) -> int:
    if motif == "":
        leve_erreur("compter : le motif ne peut pas être vide // compter: pattern cannot be empty")
    return s.count(motif)


def _decouper(s: str, sep: str) -> list[str]:
    if sep == "":
        leve_erreur("decouper : le séparateur ne peut pas être vide // decouper: separator cannot be empty")
    return s.split(sep)


def _joindre(L: list, sep: str) -> str:
    for elem in L:
        if not isinstance(elem, str):
            leve_erreur(
                f"joindre : tous les éléments de la liste doivent être des chaînes "
                f"(élément reçu : {type(elem).__name__}) // joindre: all elements must be strings"
            )
    return sep.join(L)


def _gauche(s: str, n: int) -> str:
    if n < 0:
        leve_erreur("gauche : le nombre de caractères doit être >= 0 // gauche: count must be >= 0")
    return s[:n]


def _droite(s: str, n: int) -> str:
    if n < 0:
        leve_erreur("droite : le nombre de caractères doit être >= 0 // droite: count must be >= 0")
    if n == 0:
        return ""
    return s[-n:]


def _sans_espaces(s: str) -> str:
    return "".join(c for c in s if not c.isspace())


def _est_numerique(s: str) -> bool:
    s2 = s.strip()
    if s2 == "":
        return False
    try:
        int(s2)
        return True
    except ValueError:
        pass
    try:
        f = float(s2)
        return math.isfinite(f)
    except ValueError:
        return False


def _code_ascii(s: str) -> int:
    if len(s) != 1:
        leve_erreur(f"code_ascii : la chaîne doit contenir exactement 1 caractère (reçu : {len(s)})")
    return ord(s)


def _depuis_ascii(n: int) -> str:
    if n < 0 or n > 0x10FFFF:
        leve_erreur(f"caractere : code {n} hors de la plage Unicode (0 à {0x10FFFF})")
    try:
        return chr(n)
    except (ValueError, OverflowError):
        leve_erreur(f"caractere : code {n} invalide")


# ═══════════════════════════════════════════════════════════════════════════
#   HELPERS — MATHS
# ═══════════════════════════════════════════════════════════════════════════

def _arrondi(x: int | float) -> int:
    if isinstance(x, int):
        return x
    return int(Decimal(str(x)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def _signe(x: int | float) -> int:
    if x > 0:
        return 1
    if x < 0:
        return -1
    return 0


def _puissance(base: int | float, exp: int | float) -> int | float:
    if base < 0 and isinstance(exp, float) and not exp.is_integer():
        leve_erreur(
            "puissance : base négative avec exposant non entier (résultat non réel) // "
            "puissance: negative base with non-integer exponent"
        )
    if base == 0 and exp < 0:
        leve_erreur("puissance : 0 à une puissance négative (division par zéro) // puissance: 0 to a negative power")
    if isinstance(base, int) and isinstance(exp, int) and abs(base) > 1 and exp > 20_000:
        leve_erreur("puissance : résultat trop grand (exposant > 20 000) // puissance: result too large")
    try:
        return base ** exp
    except OverflowError:
        leve_erreur("puissance : résultat trop grand pour être représenté // puissance: result too large")


def _pgcd(a: int, b: int) -> int:
    return math.gcd(a, b)


def _ppcm(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return abs(a * b) // math.gcd(a, b)


def _factorielle(n: int) -> int:
    if n < 0:
        leve_erreur("factorielle : n doit être >= 0 // factorielle: n must be >= 0")
    if n > 10_000:
        leve_erreur("factorielle : n > 10 000, résultat trop grand // factorielle: n > 10 000, result too large")
    return math.factorial(n)


def _est_premier(n: int) -> bool:
    if n < 2:
        return False
    if n == 2:
        return True
    if n % 2 == 0:
        return False
    i = 3
    while i * i <= n:
        if n % i == 0:
            return False
        i += 2
    return True


def _logarithme(x: int | float) -> float:
    if x <= 0:
        leve_erreur(f"logarithme : l'argument doit être strictement positif (reçu : {x})")
    return math.log(x)


def _sinus(x: int | float) -> float:
    return math.sin(x)


def _cosinus(x: int | float) -> float:
    return math.cos(x)

def _racine(x: int | float) -> float:
    if x < 0:
        leve_erreur(
            f"racine : impossible de calculer la racine carrée d'un nombre négatif (reçu : {x}) // "
            f"racine: cannot compute the square root of a negative number (got: {x})"
        )
    return math.sqrt(x)

# ═══════════════════════════════════════════════════════════════════════════
#   HELPERS — LISTES
# ═══════════════════════════════════════════════════════════════════════════

def _inserer(L: list, i: int, x) -> None:
    if i < -len(L) or i > len(L):
        leve_erreur(
            f"inserer : position {i} invalide, la liste a {len(L)} élément(s) "
            f"(valeurs permises : {-len(L)} à {len(L)}) // inserer: invalid position"
        )
    L.insert(i, x)


def _supprimer(L: list, i: int) -> None:
    if not L:
        leve_erreur("supprimer : la liste est vide // supprimer: the list is empty")
    if i < -len(L) or i >= len(L):
        leve_erreur(
            f"supprimer : position {i} invalide, la liste a {len(L)} élément(s) "
            f"(valeurs permises : {-len(L)} à {len(L)-1}) // supprimer: invalid position"
        )
    del L[i]


def _position(L: list, x) -> int:
    if x not in L:
        leve_erreur(
            f"position : l'élément {x!r} est absent de la liste (utilisez contient avant) // "
            f"position: element is not in the list (use contient first)"
        )
    return L.index(x)


def _somme(L: list) -> int | float:
    total = 0
    for elem in L:
        if not isinstance(elem, (int, float)) or isinstance(elem, bool):
            leve_erreur(
                f"somme : la liste doit contenir des nombres "
                f"(élément reçu : {type(elem).__name__}) // somme: list must contain numbers"
            )
        total = total + elem
    return total


def _moyenne(L: list) -> float:
    if not L:
        leve_erreur("moyenne : la liste est vide (division par zéro) // moyenne: empty list (division by zero)")
    return _somme(L) / len(L)


def _inverser_liste(L: list) -> list:
    return list(reversed(L))


def _sous_liste(L: list, debut: int, nb: int) -> list:
    if debut < 0:
        leve_erreur("sous_liste : le début doit être >= 0 // sous_liste: start must be >= 0")
    if debut > len(L):
        leve_erreur(f"sous_liste : début {debut} dépasse la taille {len(L)} // sous_liste: start beyond size")
    if nb <= 0:
        leve_erreur("sous_liste : le nombre d'éléments doit être > 0 // sous_liste: count must be > 0")
    if debut + nb > len(L):
        leve_erreur(
            f"sous_liste : extraction [{debut}..{debut+nb}] dépasse la taille {len(L)} // "
            f"sous_liste: extraction beyond size"
        )
    return L[debut:debut + nb]


def _joindre_listes(L1: list, L2: list) -> list:
    return L1 + L2


# ═══════════════════════════════════════════════════════════════════════════
#   HELPERS — ALÉATOIRE
# ═══════════════════════════════════════════════════════════════════════════

def _aleatoire(a: int, b: int) -> int:
    if a > b:
        leve_erreur(f"aleatoire : borne min ({a}) > borne max ({b}) // aleatoire: min > max")
    return random.randint(a, b)


def _graine(n: int) -> None:
    random.seed(n)


# ═══════════════════════════════════════════════════════════════════════════
#   BIBLIOTHÈQUE — CHAÎNES + MATHS
# ═══════════════════════════════════════════════════════════════════════════

BIBLIOTHEQUE: dict[str, Native] = {
    # ── CHAÎNES (existant) ────────────────────────────────────────────────
    "longueur":       Native(("chaine",), "entier", len),
    "sous_chaine":    Native(("chaine", "entier", "entier"), "chaine", _sous_chaine),
    "majuscule":      Native(("chaine",), "chaine", str.upper),
    "minuscule":      Native(("chaine",), "chaine", str.lower),
    "nettoyer":       Native(("chaine",), "chaine", str.strip),
    "position":       Native(("chaine", "chaine"), "entier", str.find),
    "contient":       Native(("chaine", "chaine"), "booleen", lambda s, m: m in s),
    "remplacer":      Native(("chaine", "chaine", "chaine"), "chaine", _remplacer),
    "commence_par":   Native(("chaine", "chaine"), "booleen", str.startswith),
    "finit_par":      Native(("chaine", "chaine"), "booleen", str.endswith),

    # ── CHAÎNES (nouveau) ─────────────────────────────────────────────────
    "inverser":       Native(("chaine",), "chaine", lambda s: s[::-1]),
    "compter":        Native(("chaine", "chaine"), "entier", _compter),
    "est_numerique":  Native(("chaine",), "booleen", _est_numerique),
    "decouper":       Native(("chaine", "chaine"), "liste", _decouper),
    "joindre":        Native(("liste chaine", "chaine"), "chaine", _joindre),
    "code_ascii":     Native(("chaine",), "entier", _code_ascii),
    "depuis_ascii":      Native(("entier",), "chaine", _depuis_ascii),
    "gauche":         Native(("chaine", "entier"), "chaine", _gauche),
    "droite":         Native(("chaine", "entier"), "chaine", _droite),
    "sans_espaces":   Native(("chaine",), "chaine", _sans_espaces),

    # ── MATHS (existant) ──────────────────────────────────────────────────
    "abs":            Native(("numerique",), "numerique", abs),
    "arrondi":        Native(("numerique",), "entier", _arrondi),
    "plancher":       Native(("numerique",), "entier", math.floor),
    "plafond":        Native(("numerique",), "entier", math.ceil),
    "min":            Native(("numerique", "numerique"), "numerique", min),
    "max":            Native(("numerique", "numerique"), "numerique", max),

    # ── MATHS (nouveau) ───────────────────────────────────────────────────
    "signe":          Native(("numerique",), "entier", _signe),
    "puissance":      Native(("numerique", "numerique"), "numerique", _puissance),
    "pgcd":           Native(("entier", "entier"), "entier", _pgcd),
    "ppcm":           Native(("entier", "entier"), "entier", _ppcm),
    "factorielle":    Native(("entier",), "entier", _factorielle),
    "est_premier":    Native(("entier",), "booleen", _est_premier),
    "logarithme":     Native(("numerique",), "reel", _logarithme),
    "sinus":          Native(("numerique",), "reel", _sinus),
    "cosinus":        Native(("numerique",), "reel", _cosinus),
    "racine":         Native(("numerique",), "reel", _racine),
    "sqrt":           Native(("numerique",), "reel", _racine),

    # ── ALÉATOIRE ─────────────────────────────────────────────────────────
    "aleatoire":      Native(("entier", "entier"), "entier", _aleatoire),
    "graine":         Native(("entier",), "rien", _graine),
}


# ═══════════════════════════════════════════════════════════════════════════
#   BIBLIOTHÈQUE — LISTES
# ═══════════════════════════════════════════════════════════════════════════

BIBLIOTHEQUE_LISTES: dict[str, Native] = {
    # ── INSTRUCTIONS (retour "rien") ──────────────────────────────────────
    "ajouter":        Native(("liste", "element"), "rien", list.append),
    "inserer":        Native(("liste", "entier", "element"), "rien", _inserer),
    "supprimer":      Native(("liste", "entier"), "rien", _supprimer),
    "vider":          Native(("liste",), "rien", list.clear),
    "trier":          Native(("liste",), "rien", list.sort),

    # ── EXPRESSIONS (retournent une valeur) ───────────────────────────────
    "longueur":       Native(("liste",), "entier", len),
    "contient":       Native(("liste", "element"), "booleen", lambda L, x: x in L),
    "position":       Native(("liste", "element"), "entier", _position),

    # ── NOUVEAU ───────────────────────────────────────────────────────────
    "somme":          Native(("liste numerique",), "numerique", _somme),
    "moyenne":        Native(("liste numerique",), "reel", _moyenne),
    "inverser_liste": Native(("liste",), "liste", _inverser_liste),
    "sous_liste":     Native(("liste", "entier", "entier"), "liste", _sous_liste),
    "joindre_listes": Native(("liste", "liste"), "liste", _joindre_listes),
}
