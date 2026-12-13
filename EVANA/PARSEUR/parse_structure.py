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
from UTILS.utils import sans_accents

MOTEURS_CONNUS = {"python"}

class Parse_Structure:

    def parse_algorithme(self) -> Algorithme:
        self.consommer("mots_cles", "algorithme")
        index_nom: int = self.position
        self.consommer("identifiant")

        # ✅ V1 : lignes de moteur avant fonctions/procédures
        moteurs: list[MoteurImport] = []
        while self.est_debut_moteur():
            moteurs.extend(self.parse_moteur_import())

        # Les differents blocs pour recevoir les retours et former l'AST
        Fonction_bloc: list[Fonction] = []
        Procedure_bloc: list[Procedure] = []
        # Fin des blocs
        while (self.tokens[self.position]["valeur"] in ("fonction", "procedure")) :
            if self.tokens[self.position]["valeur"] == "fonction" :
                Fonction_bloc.append(self.parse_fonction())
            else :
                Procedure_bloc.append(self.parse_procedure())

        declaration = self.parse_declaration()
        corps_complet: list[Instruction] = self.parse_corps()

        return Algorithme(
            nom=self.tokens[index_nom]["valeur"],
            fonctions=Fonction_bloc,
            procedures=Procedure_bloc,
            declarations=declaration,
            corps=corps_complet,
            moteurs=moteurs,
            ligne=self.tokens[index_nom]["ligne"],
            nom_original=self.tokens[index_nom]["valeur_original"],
        )

    def est_debut_moteur(self) -> bool:
        """Détecte `Python: ` en début de ligne de moteur."""
        return (
            self.token_courant()["type"] == "identifiant"
            and self.token_courant()["valeur"] in MOTEURS_CONNUS
            and self.token_suivant()["type"] == "declaration_type"
            and self.token_suivant()["valeur"] == ":"
        )

    def parse_moteur_import(self) -> list[MoteurImport]:
        """`Python: inclure <module>` OU `Python: depuis <module> inclure <nom> [alias <n>], ...`"""
        token_debut = self.token_courant()

        moteur: str = self.token_courant()["valeur"]
        moteur_original: str = self.token_courant()["valeur_original"]
        self.consommer("identifiant")
        self.consommer("declaration_type", ":")

        # Forme 1 : Python: inclure <module>
        if self.token_courant()["type"] == "mots_cles" and self.token_courant()["valeur"] == "inclure":
            self.consommer("mots_cles", "inclure")
            module: str = self.token_courant()["valeur"]
            module_original: str = self.token_courant()["valeur_original"]
            self.consommer("identifiant")
            self.fin_de_ligne()
            return [MoteurImport(
                moteur=moteur,
                module=module,
                nom_externe="*",
                nom_evana="*",
                parametres=[],
                retour="inconnu",
                est_fonction=True,
                est_module_entier=True,
                ligne=token_debut["ligne"],
                moteur_original=moteur_original,
                module_original=module_original,
            )]

        # Forme 2 : Python: depuis <module> inclure <nom> [alias <n>], ...
        self.consommer("mots_cles", "depuis")
        module: str = self.token_courant()["valeur"]
        module_original: str = self.token_courant()["valeur_original"]
        self.consommer("identifiant")
        self.consommer("mots_cles", "inclure")

        resultat: list[MoteurImport] = []
        while True:
            nom_externe: str = self.token_courant()["valeur_original"]
            self.consommer("identifiant")

            nom_evana: str = sans_accents(nom_externe)
            if (self.token_courant()["type"] == "mots_cles"
                    and self.token_courant()["valeur"] == "alias"):
                self.consommer("mots_cles", "alias")
                nom_evana = self.token_courant()["valeur"]
                self.consommer("identifiant")

            resultat.append(MoteurImport(
                moteur=moteur,
                moteur_original=moteur_original,
                module=module,
                module_original=module_original,
                nom_externe=nom_externe,
                nom_evana=nom_evana,
                parametres=[],
                retour="inconnu",
                est_fonction=True,
                est_module_entier=False,
                ligne=token_debut["ligne"],
            ))

            if self.token_courant()["type"] == "separateur":
                self.consommer("separateur")
                continue
            break

        self.fin_de_ligne()
        return resultat

    def parse_fonction(self) -> Fonction:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "fonction")
        nom: str = str(self.token_courant()["valeur"])
        nom_original: str = str(self.token_courant()["valeur_original"])
        self.consommer("identifiant")
        parametre: list[Parametre] = self.parse_parametres()
        self.consommer("declaration_type")
        
        retour_est_tableau = False
        if self.token_courant()["valeur"] == "tableau":
            retour_est_tableau = True
            self.consommer("mots_cles", "tableau")
        
        type_retour: str = str(self.token_courant()["valeur"])
        if type_retour not in LES_TYPES_PRIS :
            self.erreur(f"Type de retour '{type_retour}' non pris en charge.")
            
        self.consommer("mots_cles")
        declaration: list[Declaration] = self.parse_declaration()
        corps_complet: list[Instruction] = self.parse_corps()
    
        return Fonction(
            nom=nom,
            parametres=parametre,
            type_retour=type_retour,
            declarations=declaration,
            corps=corps_complet,
            retour_est_tableau=retour_est_tableau,
            ligne=token_debut["ligne"],
            nom_original=nom_original,
        )

    def parse_retourne(self) -> Retourne:
        token_debut = self.token_courant()
        self.consommer("mots_cles", "retourne")
        valeur: Expression = self.parse_expression()
        return Retourne(valeur, token_debut["ligne"])

    def parse_procedure(self) -> Procedure:
        token_debut = self.token_courant()
        self.consommer( "mots_cles","procedure")
        nom: str = self.token_courant()["valeur"]
        nom_original: str = str(self.token_courant()["valeur_original"])
        self.consommer("identifiant")
        parametre: list[Parametre] = self.parse_parametres()
        declaration: list[Declaration] = self.parse_declaration()
        corps_complet: list[Instruction] = self.parse_corps()

        return Procedure(
            nom=nom,
            parametres=parametre,
            declarations=declaration,
            corps=corps_complet,
            ligne=token_debut["ligne"],
            nom_original=nom_original,
        )

    def parse_aide_parametre(self) -> Parametre:
        token_debut = self.token_courant()
        nom: str = self.token_courant()["valeur"]
        nom_original: str = str(self.token_courant()["valeur_original"])
        self.consommer("identifiant")
        self.consommer("declaration_type")
        
        est_tableau = False
        if self.token_courant()["valeur"] == "tableau":
            est_tableau = True
            self.consommer("mots_cles", "tableau")

        le_type: str = self.token_courant()["valeur"]
        if self.token_courant()["valeur"] not in LES_TYPES_PRIS :
            self.erreur(f"{self.token_courant()['valeur']} type non pris en charge.", token_debut["ligne"])
        self.consommer("mots_cles")

        return Parametre(
            nom=nom,
            type=le_type,
            est_tableau=est_tableau,
            ligne=token_debut["ligne"],
            nom_original=nom_original,
        )

    def parse_parametres(self) -> list[Parametre]:
        self.consommer("PAREN_OUVRANT")
        arguments: list[Parametre] = []
        while(self.token_courant()["type"] != "PAREN_FERMANT") :
            arguments.append(self.parse_aide_parametre())
            if self.token_courant()["type"] == "separateur" :
                self.consommer("separateur")
        self.consommer("PAREN_FERMANT")

        return arguments
