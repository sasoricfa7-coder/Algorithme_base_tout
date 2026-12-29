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

class Parse_Instructions:

    def parse_instruction(self) -> Instruction:
        token_debut = self.token_courant()
        if token_debut["type"] == "identifiant":
            return self.parse_instruction_identifiant()
        methode = self._dispatch_instruction.get(token_debut["valeur"])
        if methode is None:
            self.erreur("voici ce qui était attendu : Identifiant | un mots clé", token_debut["ligne"])
        return methode()

    def parse_instruction_identifiant(self) -> Instruction:
        token_debut = self.token_courant()
        if self.token_suivant()["type"] == "operateurs_affectation":
            return self.parse_affectation()

        elif self.token_suivant()["type"] == "CROCHET_OUVRANT":
            nom: str = token_debut["valeur"]
            nom_original: str = self.token_courant()["valeur_original"]
            self.consommer("identifiant")
            les_arguments = self.parse_indices_crochets()
            if self.token_courant()["type"] == "operateurs_affectation":
                self.consommer("operateurs_affectation")
                retour: Expression = self.parse_expression()
                return Affectation(
                    cible=Indexation(
                        nom=nom,
                        indices=les_arguments,
                        ligne=token_debut["ligne"],
                        nom_original=nom_original,
                        crochets=True,
                        ),
                    valeur=retour,
                    ligne=token_debut["ligne"],
                )
            else:
                self.erreur(
                    "Un indice ne peut pas être une instruction à lui seul // An index cannot be a statement on its own 🚫",
                    token_debut["ligne"],
                )
            
        elif self.token_suivant()["type"] == "PAREN_OUVRANT":
            nom: str = token_debut["valeur"]
            nom_original: str = self.token_courant()["valeur_original"]
            self.consommer("identifiant")
            les_arguments = self.parse_arguments()
            if self.token_courant()["type"] == "operateurs_affectation":
                self.consommer("operateurs_affectation")
                retour: Expression = self.parse_expression()
                return Affectation(
                    cible=Indexation(
                        nom=nom,
                        indices=les_arguments,
                        ligne=token_debut["ligne"],
                        nom_original=nom_original,
                        ),
                    valeur=retour,
                    ligne=token_debut["ligne"],
                )
            else:
                return AppelInstruction(
                    nom=nom,
                    arguments=les_arguments,
                    ligne=token_debut["ligne"],
                    nom_original=nom_original,
                )
        else:
            self.erreur("Instruction invalide : identifiant tout seul", token_debut["ligne"])

    def parse_affectation(self) -> Affectation:
        token_debut = self.token_courant()
        nom: str = self.token_courant()["valeur"]
        nom_original: str = self.token_courant()["valeur_original"]
        self.consommer("identifiant")
        self.consommer("operateurs_affectation")
        retour: Expression = self.parse_expression()
        return Affectation(
            cible=Identifiant(
                nom=nom,
                ligne=token_debut["ligne"],
                nom_original=nom_original
            ),
            valeur=retour,
            ligne=token_debut["ligne"],
        )

    def parse_ecrire(self) -> Ecrire:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "ecrire")
        self.consommer("PAREN_OUVRANT")
        arguments: list[Expression] = []
        fin: Expression | None = None

        if self.token_courant()["type"] != "PAREN_FERMANT":
            if self._est_fin_argument():
                fin = self._parse_fin_argument()
            else:
                arguments.append(self.parse_expression())
                while self.token_courant()["type"] == "separateur":
                    self.consommer("separateur")
                    if self._est_fin_argument():
                        fin = self._parse_fin_argument()
                        break
                    arguments.append(self.parse_expression())

        self.consommer("PAREN_FERMANT")
        return Ecrire(arguments, token_debut["ligne"], fin)

    def _est_fin_argument(self) -> bool:
        """Détecte `fin(` (mots_cles + parenthèse ouvrante)."""
        return (
            self.token_courant()["type"] == "mots_cles"
            and self.token_courant()["valeur"] == "fin"
            and self.token_suivant()["type"] == "PAREN_OUVRANT"
        )

    def _parse_fin_argument(self) -> Expression:
        self.consommer("mots_cles", "fin")
        self.consommer("PAREN_OUVRANT")
        expr = self.parse_expression()
        self.consommer("PAREN_FERMANT")
        return expr

    def parse_indices_crochets(self) -> list[Expression]:
        token_debut = self.token_courant()
        self.consommer("CROCHET_OUVRANT")
        les_arguments: list[Expression] = []
        if self.token_courant()["type"] != "CROCHET_FERMANT":
            les_arguments.append(self.parse_expression())
            while self.token_courant()["type"] == "separateur":
                self.consommer("separateur")
                les_arguments.append(self.parse_expression())

        self.consommer("CROCHET_FERMANT")
        if not les_arguments:
            self.erreur(
                "Un indice est attendu entre les crochets // An index is expected between the brackets 🚫",
                token_debut["ligne"],
            )
        return les_arguments

    def parse_arguments(self) -> list[Expression]:
        token_debut = self.token_courant()
        if self.token_courant()["type"] == "PAREN_OUVRANT":
            self.consommer("PAREN_OUVRANT")
        elif self.token_courant()["type"] == "CROCHET_OUVRANT":
            self.consommer("CROCHET_OUVRANT")
        les_arguments: list[Expression] = []
        if self.token_courant()["type"] != "PAREN_FERMANT" or self.token_courant()["type"] != "CROCHET_OUVRANT":
            les_arguments.append(self.parse_expression())
            while self.token_courant()["type"] == "separateur":
                self.consommer("separateur")
                les_arguments.append(self.parse_expression())

        if self.token_courant()["type"] == "PAREN_FERMANT":
            self.consommer("PAREN_FERMANT")
        elif self.token_courant()["type"] == "CROCHET_FERMANT":
            self.consommer("CROCHET_FERMANT")
        return les_arguments


    def parse_lire(self) -> Lire:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "lire")
        self.consommer("PAREN_OUVRANT")
        cibles: list[Identifiant | Indexation] = []
        cibles.append(self.parse_cible())
        while self.token_courant()["type"] == "separateur" :
            self.consommer("separateur")
            cibles.append(self.parse_cible())
        self.consommer("PAREN_FERMANT")
        return Lire(cibles, token_debut["ligne"])


    def parse_cible(self) -> Identifiant | Indexation:
        token_debut = self.token_courant()
        nom: str = self.token_courant()["valeur"]
        nom_original: str = self.token_courant()["valeur_original"]
        self.consommer("identifiant")

        if self.token_courant()["type"] == "CROCHET_OUVRANT" :
            indices = self.parse_indices_crochets()
            return Indexation(
                nom=nom,
                indices=indices,
                ligne=token_debut["ligne"],
                nom_original=nom_original,
                crochets=True,
            )
        
        if self.token_courant()["type"] == "PAREN_OUVRANT" :
            indices = self.parse_arguments()
            return Indexation(
                nom=nom,
                indices=indices,
                ligne=token_debut["ligne"],
                nom_original=nom_original,
            )
        return Identifiant(
            nom=nom,
            ligne=token_debut["ligne"],
            nom_original=nom_original,
        )
