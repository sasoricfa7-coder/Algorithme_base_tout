# EVANA - pseudo-code algorithmique en français
# Copyright (C) 2026 SASORI
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as
# published by the Free Software Foundation, either version 3 of the
# License, or (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

from TYPES_CREER.__parseur import *

class Parse_Declarations:

    def parse_declaration(self) -> list[Declaration]:
        token_debut = self.token_courant()
        Variable_bloc: list[DeclarationVariable] = []
        Constante_bloc: list[DeclarationConstante] = []
        
        vus: set[str] = set()
        while self.token_courant()["valeur"] in ("variable", "constante") :
            mot = self.token_courant()["valeur"]
            if mot in vus :
                self.erreur(f'Bloc "{mot}" déjà déclaré // "{mot}" block already declared 🚫', token_debut["ligne"])    
            vus.add(mot)
            if mot == "variable" :
                Variable_bloc += self.parse_bloc_variables()
            else :
                Constante_bloc += self.parse_bloc_constantes()
        return Variable_bloc + Constante_bloc

    def parse_bloc_constantes(self) -> list[Declaration]:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "constante")
        resultats: list[Declaration] = []
        while self.token_courant()["valeur"] in ("tableau", "liste") or self.token_courant()["type"] == "identifiant" :
            if self.token_courant()["valeur"] == "tableau" :
                resultats.append(self.aide_constante_tableau())
            elif self.token_courant()["valeur"] == "liste" :
                resultats.append(self.aide_constante_liste())
            else :
                resultats.append(self.parse_aide_constante())

        if not resultats:
            tok = self.token_courant()
            if (tok["type"] not in ("identifiant", "FIN_FICHIER") and tok["valeur_original"]
                    and self.token_suivant()["type"] in ("declaration_type", "separateur", "operateurs_affectation")):
                self.erreur(
                    f"'{tok['valeur_original']}' est un mot réservé d'EVANA : choisissez un autre nom // "
                    f"'{tok['valeur_original']}' is an EVANA reserved word: choose another name",
                    tok["ligne"],
                )
            self.erreur("Un bloc 'constante' doit contenir au moins une déclaration 🚫", token_debut["ligne"])

        return resultats

    def parse_aide_constante(self) -> DeclarationConstante:
        token_debut = self.token_courant()
        nom: str = self.token_courant()["valeur"]
        nom_original: str = self.token_courant()["valeur_original"]
        self.consommer("identifiant")
        self.consommer("operateurs_affectation")
        valeur: Expression = self.parse_expression()

        self.fin_de_ligne()
        # ✅ Déléguer le type de la constante à l'analyseur sémantique
        return DeclarationConstante(
            nom=nom,
            valeur=valeur,
            type=None,
            ligne=token_debut["ligne"],
            nom_original=nom_original,
        )

    def aide_constante_liste(self) -> DeclarationListe:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "liste")
        nom: str = self.token_courant()["valeur"]
        nom_original: str = self.token_courant()["valeur_original"]
        self.consommer("identifiant")
        self.consommer("operateurs_affectation")
        les_arguments = self.parse_arguments()

        self.fin_de_ligne()
        return DeclarationListe(
            nom=nom,
            type=None,
            ligne=token_debut["ligne"],
            nom_original=nom_original,
            valeurs_initiales=les_arguments,
        )

    def aide_constante_tableau(self) -> DeclarationTableau:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "tableau")
        nom: str = self.token_courant()["valeur"]
        nom_original: str = self.token_courant()["valeur_original"]
        self.consommer("identifiant")
        self.consommer("operateurs_affectation")
        les_arguments = self.parse_arguments()

        self.fin_de_ligne()
        return DeclarationTableau(
            nom=nom,
            type=None,
            dimensions=None,
            valeurs_initiales=les_arguments,
            ligne=token_debut["ligne"],
            nom_original=nom_original,
        )


    def parse_aide_liste(self)-> list[Declaration]:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "liste")
        les_listes: list[tuple[str, str]] = []
        # 1. Première liste
        les_listes.append((self.token_courant()["valeur"], self.token_courant()["valeur_original"],))
        self.consommer("identifiant")
        if self.token_courant()["type"] == "PAREN_OUVRANT":
            self.erreur(
                "Une liste n'a pas de taille : écrivez 'liste L: entier' // A list has no size: write 'liste L: entier' 🚫"
            )

        while self.token_courant()["type"] == "separateur":
            self.consommer("separateur")
            les_listes.append((self.token_courant()["valeur"], self.token_courant()["valeur_original"],))
            self.consommer("identifiant")

        self.consommer("declaration_type")
        type_: str = self.token_courant()["valeur"]
        if type_ not in LES_TYPES_PRIS:
            self.erreur(
                f"Type '{type_}' non pris en charge pour une liste // Type '{type_}' is not supported for a list 🚫",
                token_debut["ligne"],
            )

        self.consommer("mots_cles")

        # 4. On construit le résultat
        resultats: list[Declaration] = []
        for n, n_original in les_listes:
            resultats.append(
                DeclarationListe(
                    nom=n,
                    type=type_,
                    ligne=token_debut["ligne"],
                    nom_original=n_original,
                )
            )
        return resultats
                      

    def parse_bloc_variables(self) -> list[Declaration]:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "variable")
        resultats: list[Declaration] = []
        while self.token_courant()["valeur"] in ("tableau", "liste") or self.token_courant()["type"] == "identifiant" :
            if self.token_courant()["valeur"] == "tableau" :
                resultats += self.parse_aide_tableau()
            elif self.token_courant()["valeur"] == "liste" :
                resultats += self.parse_aide_liste()
            else :
                resultats.extend(self.parse_aide_variable())

        if not resultats:
            tok = self.token_courant()
            if (tok["type"] not in ("identifiant", "FIN_FICHIER") and tok["valeur_original"]
                    and self.token_suivant()["type"] in ("declaration_type", "separateur", "operateurs_affectation")):
                self.erreur(
                    f"'{tok['valeur_original']}' est un mot réservé d'EVANA : choisissez un autre nom // "
                    f"'{tok['valeur_original']}' is an EVANA reserved word: choose another name",
                    tok["ligne"],
                )
            self.erreur("Un bloc 'variable' doit contenir au moins une déclaration 🚫", token_debut["ligne"])
        return resultats

    def parse_aide_variable(self) -> list[DeclarationVariable]:
        token_debut = self.token_courant()
        noms: list[str] = []
        noms_originaux: list[str] = []
        noms.append(self.token_courant()["valeur"])
        noms_originaux.append(self.token_courant()["valeur_original"])
        self.consommer("identifiant")
        while self.token_courant()["type"] == "separateur" :
            self.consommer("separateur")
            noms.append(self.token_courant()["valeur"])
            noms_originaux.append(self.token_courant()["valeur_original"])
            self.consommer("identifiant")
        self.consommer("declaration_type")
        type_: str = self.token_courant()["valeur"]
        if type_ not in LES_TYPES_PRIS :
            if type_ in ("depuis", "inclure"):
                self.erreur(
                    "Les lignes de moteur ('Python: …') doivent suivre directement 'Algorithme' // "
                    "Engine lines must directly follow 'Algorithme'",
                    token_debut["ligne"],
                )
            self.erreur(f"{type_} non pris en charge dans le langage EVANA", token_debut["ligne"])
        self.consommer("mots_cles")
        
        return [
            DeclarationVariable(
                nom=nom,
                type=type_,
                nom_original=nom_original,
                ligne=token_debut["ligne"],
            )
            for nom, nom_original in zip(noms, noms_originaux)
        ]

    def parse_aide_tableau(self) -> list[Declaration]:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "tableau")
        
        tableaux: list[tuple[str, list[Expression]]] = []
        
        # 1. Premier tableau
        nom: str = self.token_courant()["valeur"]
        nom_original: str = self.token_courant()["valeur_original"]
        self.consommer("identifiant")
        self.consommer("PAREN_OUVRANT")
        dimensions: list[Expression] = [self.parse_expression()]
        if self.token_courant()["type"] == "separateur":
            self.consommer("separateur")
            dimensions.append(self.parse_expression())
        self.consommer("PAREN_FERMANT")
        
        nb_dim = len(dimensions)
        tableaux.append((nom, nom_original, dimensions))
        
        # 2. Tableaux suivants
        while self.token_courant()["type"] == "separateur":
            self.consommer("separateur")
            
            # On s'attend obligatoirement à un autre tableau
            if self.token_courant()["type"] == "identifiant" and self.token_suivant()["type"] == "PAREN_OUVRANT":
                nom2: str = self.token_courant()["valeur"]
                nom_original: str = self.token_courant()["valeur_original"]
                self.consommer("identifiant")
                self.consommer("PAREN_OUVRANT")
                dims2: list[Expression] = [self.parse_expression()]
                if self.token_courant()["type"] == "separateur":
                    self.consommer("separateur")
                    dims2.append(self.parse_expression())
                self.consommer("PAREN_FERMANT")

                # ✅ Vérification de la dimension avec message détaillé
                if len(dims2) != nb_dim:
                    self.erreur(
                        f"Impossible de mélanger des dimensions différentes : "
                        f"le tableau '{nom}' est en {nb_dim}D, "
                        f"mais '{nom2}' est en {len(dims2)}D. "
                        f"Tous les tableaux d'une même ligne doivent avoir la même dimension. 🚫",
                        token_debut["ligne"],
                    )
                
                tableaux.append((nom2, nom_original, dims2))
            else:
                # ✅ Si ce n'est pas un tableau, on bloque avec message détaillé
                val = self.token_courant()["valeur"]
                self.erreur(
                    f"Impossible de mélanger tableaux et variables : "
                    f"le tableau '{nom}' ne peut pas être déclaré sur la même ligne que '{val}'. "
                    f"Déclarez les tableaux et les variables sur des lignes séparées. 🚫",
                    token_debut["ligne"],
                )

        # 3. Le type commun
        self.consommer("declaration_type")
        type_: str = self.token_courant()["valeur"]
        if type_ not in LES_TYPES_PRIS:
            if type_ in ("depuis", "inclure"):
                self.erreur(
                    "Les lignes de moteur ('Python: …') doivent suivre directement 'Algorithme' // "
                    "Engine lines must directly follow 'Algorithme'",
                    token_debut["ligne"],
                )
            self.erreur(f"{type_} non pris en charge dans le langage EVA", token_debut["ligne"])
        self.consommer("mots_cles")

        # 4. On construit le résultat
        resultats: list[Declaration] = []
        for t_nom, nom_original, t_dims in tableaux:
            resultats.append(
                DeclarationTableau(
                    nom=t_nom,
                    type=type_,
                    dimensions=t_dims,
                    ligne=token_debut["ligne"],
                    nom_original=nom_original,
                )
            )

        return resultats
