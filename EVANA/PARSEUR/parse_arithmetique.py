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

class Parse_Arithmetique:

    def parse_additif(self) -> Expression:
        token_debut = self.token_courant()
        gauche: Expression = self.parse_multiplicatif()
        while  self.token_courant()["type"] == "operateurs_arihmetiques" and self.token_courant()["valeur"] in ("+", "-") :
            operateur: str = self.token_courant()["valeur"]
            self.consommer("operateurs_arihmetiques")
            droite: Expression = self.parse_multiplicatif()
            gauche = OperationBinaire(operateur, gauche, droite, token_debut["ligne"])
        return gauche

    def parse_multiplicatif(self) -> Expression:
        token_debut = self.token_courant()
        gauche: Expression = self.parse_unaire()
        while  self.token_courant()["type"] == "operateurs_arihmetiques" and self.token_courant()["valeur"] in ("*", "/", "mod", "div") :
            operateur: str = self.token_courant()["valeur"]
            self.consommer("operateurs_arihmetiques")
            droite: Expression = self.parse_unaire()
            gauche = OperationBinaire(operateur, gauche, droite, token_debut["ligne"])
        return gauche

    def parse_unaire(self) -> Expression:
        token_debut = self.token_courant()
        if  self.token_courant()["type"] == "operateurs_arihmetiques" and self.token_courant()["valeur"] in ("+", "-") :
            operateur: str = self.token_courant()["valeur"]
            self.consommer("operateurs_arihmetiques")
            operande: Expression = self.parse_unaire()
            return OperationUnaire(operateur, operande, token_debut["ligne"])
        return self.parse_puissance()

    def parse_puissance(self) -> Expression:
        token_debut = self.token_courant()
        gauche: Expression = self.parse_primaire()
        if  self.token_courant()["type"] == "operateurs_arihmetiques" and self.token_courant()["valeur"] == "^" :
            operateur: str = str(self.token_courant()["valeur"])
            self.consommer("operateurs_arihmetiques", "^")
            droite: Expression = self.parse_unaire()  # exposant : accepte 2^-1, récursion à droite
            return OperationBinaire(operateur, gauche, droite, token_debut["ligne"])
        return gauche

    def parse_primaire(self) -> Expression:
        token: Token = self.token_courant()
        type_token: str = token["type"]
        valeur_token = token["valeur"]

        if type_token == "NOMBRE" :
            self.consommer("NOMBRE")
            return Nombre(valeur_token, token["ligne"])

        elif type_token == "CHAINE_CARACTERE" :
            self.consommer("CHAINE_CARACTERE")
            return ChaineCaractere(str(valeur_token), token["ligne"])

        elif type_token == "CARACTERE" :
            self.consommer("CARACTERE")
            return Caractere(str(valeur_token), token["ligne"])

        elif type_token == "valeur_booleen" :
            self.consommer("valeur_booleen")
            return Booleen(valeur_token == "vrai", token["ligne"])

        elif type_token == "identifiant" :
            nom: str = str(valeur_token)
            self.consommer("identifiant")
            if self.token_courant()["type"] == "CROCHET_OUVRANT" :
                indices = self.parse_indices_crochets()
                return Indexation(
                    nom=nom,
                    indices=indices,
                    ligne=token["ligne"],
                    nom_original=token["valeur_original"],
                    crochets=True,
                )
            if self.token_courant()["type"] == "PAREN_OUVRANT" :
                les_arguments: list[Expression] = self.parse_arguments()
                return AppelFonction(
                    nom=nom,
                    arguments=les_arguments,
                    ligne=token["ligne"],
                    nom_original=token["valeur_original"],
                )
            return Identifiant(
                nom=nom,
                ligne=token["ligne"],
                nom_original=token["valeur_original"],
            )

        elif type_token == "PAREN_OUVRANT" :
            self.consommer("PAREN_OUVRANT")
            expr: Expression = self.parse_expression()
            self.consommer("PAREN_FERMANT")
            return expr

        elif type_token == "CROCHET_OUVRANT":
            self.consommer("CROCHET_OUVRANT")
            elements: list[Expression] = []
            if self.token_courant()["type"] != "CROCHET_FERMANT":
                elements.append(self.parse_expression())
                while self.token_courant()["type"] == "separateur":
                    self.consommer("separateur")
                    elements.append(self.parse_expression())
            self.consommer("CROCHET_FERMANT")
            return ListeLitterale(elements, token["ligne"])

        elif type_token == "mots_cles" and valeur_token in self.fonctions_bases:
            nom: str = str(valeur_token)
            self.consommer("mots_cles")
            les_arguments: list[Expression] = self.parse_arguments()
            return AppelFonction(
                nom=nom,
                arguments=les_arguments,
                ligne=token["ligne"],
                nom_original=token["valeur_original"],
            )

        elif type_token == "CHAINE_INTERPOLEE_DEBUT":
            self.consommer("CHAINE_INTERPOLEE_DEBUT")
            parties: list[Expression] = []
            while self.token_courant()["type"] != "CHAINE_INTERPOLEE_FIN":
                if self.token_courant()["type"] == "CHAINE_MORCEAU":
                    parties.append(ChaineCaractere(self.token_courant()["valeur"], token["ligne"]))
                    self.consommer("CHAINE_MORCEAU")
                elif self.token_courant()["type"] == "INTERPOLATION_DEBUT":
                    self.consommer("INTERPOLATION_DEBUT")
                    parties.append(self.parse_expression())
                    self.consommer("INTERPOLATION_FIN")
                else:
                    self.erreur(f"Token inattendu dans une interpolation : {self.token_courant()['type']}")
            self.consommer("CHAINE_INTERPOLEE_FIN")
            return Interpolation(parties, token["ligne"])
        
        else :
            self.erreur(f"Expression inattendue : token '{type_token}' ({valeur_token})")
