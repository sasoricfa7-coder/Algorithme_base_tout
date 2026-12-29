# ⚖️ DÉCISIONS DE CONCEPTION

![décisions](https://img.shields.io/badge/d%C3%A9cisions-class%C3%A9es-blue) ![règle](https://img.shields.io/badge/ne%20pas%20rouvrir-sans%20raison-red)

> Une limite écrite n'est pas un défaut, c'est une décision. Chaque ligne a son **pourquoi**. Pour ajouter une décision : nouvelle ligne `Dn`, date, pourquoi.

## 🧩 Langage de base (voir aussi `.assistance/limitte_volontaire.txt`)

| # | Décision | Pourquoi |
|---|---|---|
| D1 | Compatibilité 100 % avec le pseudo-code de Hassan El Bahi (le cœur ne s'étend pas) | un élève qui suit le cours écrit exactement ce que le prof écrit |
| D2 | Les extensions (moteurs, listes, natives…) sont des **ajouts séparés** | ne jamais modifier le pseudo-code de référence |
| D3 | Donnée déclarée mais inutilisée → le programme ne s'exécute pas | idée du Go, étendue aux fonctions/procédures |
| D4 | Pas de concaténation `+` sur les chaînes | `Ecrire(a, b)` suffit |
| D5 | Séparateur décimal = point ; `racine` et `sqrt` natifs | ils le sont dans le cours du prof |
| D6 | Affichage entiers avec `_` (`1_000`) | lisibilité voulue par SASORI |

## 📦 Tableaux et listes

| # | Décision | Pourquoi |
|---|---|---|
| D7 | Tableaux : `()` ; listes : `[]` | deux notions différentes, deux notations, pas de confusion |
| D8 | Tableau de taille ≤ 1 refusé (message précis pour 0 / 1 / négatif) | une variable simple suffit ; le message évite de croire à un bug |
| D9 | Indices négatifs **pour les listes seulement** | tableaux = taille fixe, listes = confort |
| D10 | Affectation `b ← a` d'une liste = **copie** | pas d'alias caché pour les élèves |
| D11 | Message de type d'élément : « le tableau 'm' est de type 'entier' : ses éléments doivent être de type… » | plus clair que « n(0) est un entier et ne peut pas recevoir… » |
| D12 | Listes en paramètre : `L: liste entier` ; retour `: liste entier` ; **par valeur** | cohérent avec D10 et la copie profonde des tableaux ; pour récupérer : `n ← f(n)` |
| D13 | `trier` sur des booléens → **refusé** (à implémenter) | un booléen n'a pas d'ordre naturel pour un élève |
| D14 | Une liste seulement alimentée par `ajouter` est acceptée | c'est un usage normal (test à supprimer) |
| D15 | `remplacer("abc", "", "x")` : décision de SASORI (il n'y voit pas de problème ; `compter`/`decouper` refusent le motif vide) | garder cohérent si possible, mais c'est son choix |

## 🔧 Natives

| # | Décision | Pourquoi |
|---|---|---|
| D16 | Natives dans `TYPES_CREER/NATIFS/` ; façade `__natifs.py` | fichiers ≤ ~200 lignes, regroupés par thème |
| D17 | `caractere` est un **type** → la native s'appelle `depuis_ascii` | un mot-clé ne peut pas être un nom de fonction |
| D18 | Natives de liste typées par le 1er argument (`"liste chaine"`, `"liste numerique"`) | le sémantique sait ce que renvoie l'appel |
| D19 | Toute nouvelle librairie / écosystème sera écrit **en EVA pure** | SASORI, `futur.txt` |

## 🔤 Paramètres nommés (reporté)

| # | Décision | Pourquoi |
|---|---|---|
| D20 | Pas maintenant. Si un jour : `calcul(b: 3, a: 5)` | `<--` est déjà l'affectation ; après les listes |

## 🌐 Dépôt

| # | Décision | Pourquoi |
|---|---|---|
| D21 | Source de vérité = **Nest** (Pijul) ; GitHub = miroir (sync toutes les 2 h, écrase tout sauf `.github/`) | décision de SASORI ; les workflows se modifient sur GitHub seulement |
| D22 | SASORI est seul contributeur | pas de CONTRIBUTING, pas de sur-ingénierie |
