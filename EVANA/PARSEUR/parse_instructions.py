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


    def parse_instruction(self) -> Instruction :
        token_debut = self.token_courant()
        if token_debut["type"] == "identifiant" :
            if self.token_suivant()["type"] == "operateurs_affectation" :
                return self.parse_affectation()
            elif (self.token_suivant()["type"] == "PAREN_OUVRANT") :
                nom: str = token_debut["valeur"]
                self.consommer("identifiant")
                les_arguments = self.parse_arguments()
                if self.token_courant()["type"] == "operateurs_affectation" :
                    self.consommer("operateurs_affectation")
                    retour: Expression = self.parse_expression()
                    return Affectation(Indexation(nom, les_arguments, token_debut["ligne"]), retour, token_debut["ligne"])
                else :
                    return AppelInstruction(nom, les_arguments, token_debut["ligne"])
            else :
                self.erreur("Instruction invalide : identifiant tout seul", token_debut["ligne"])
        else :
            match token_debut["valeur"] :
                case "ecrire" : return self.parse_ecrire()
                case "lire" : return self.parse_lire()
                case "si" : return self.parse_si()
                case "cas": return self.parse_cas()
                case "pour": return self.parse_pour()
                case "tant que" : return self.parse_tant_que()
                case "repeter" : return self.parse_repeter()
                case "retourne" : return self.parse_retourne()
                case _ : self.erreur("voici ce qui était attendu : Identifiant | un mots clé", token_debut["ligne"])

    def parse_affectation(self) -> Affectation:
        token_debut = self.token_courant()
        nom: str = self.token_courant()["valeur"]
        self.consommer("identifiant")
        self.consommer("operateurs_affectation")
        retour: Expression = self.parse_expression()
        return Affectation(Identifiant(nom, token_debut["ligne"]), retour, token_debut["ligne"])

    def parse_ecrire(self) -> Ecrire:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "ecrire")
        return Ecrire(self.parse_arguments(), token_debut["ligne"])

    def parse_arguments(self) -> list[Expression]:
        self.consommer("PAREN_OUVRANT")
        les_arguments: list[Expression] = []
        if self.token_courant()["type"] != "PAREN_FERMANT":
            les_arguments.append(self.parse_expression())
            while self.token_courant()["type"] == "separateur":
                self.consommer("separateur")
                les_arguments.append(self.parse_expression())

        self.consommer("PAREN_FERMANT")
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
        self.consommer("identifiant")
        if self.token_courant()["type"] == "PAREN_OUVRANT" :
            indices = self.parse_arguments()
            return Indexation(nom, indices, token_debut["ligne"])
        return Identifiant(nom, token_debut["ligne"])

