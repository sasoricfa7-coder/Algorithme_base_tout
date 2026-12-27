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
from TYPES_CREER import __config as config_globale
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
            and self.token_suivant()["type"] == "declaration_type"
            and self.token_suivant()["valeur"] == ":"
        )

    def lire_nom_externe(self, apres_virgule: bool = False) -> tuple[str, str]:
        """Lit un nom du moteur : (nom normalisé, nom original). Un mot réservé d'EVANA doit avoir un alias."""
        tok = self.token_courant()
        if tok["type"] == "identifiant":
            self.avancer()
            return tok["valeur"], tok["valeur_original"]
        suivant = self.token_suivant()
        est_mot = bool(tok.get("valeur_original")) and tok["type"] not in ("FIN_FICHIER", "PAREN_OUVRANT", "PAREN_FERMANT", "separateur", "declaration_type")
        if est_mot and suivant["type"] == "mots_cles" and suivant["valeur"] == "alias":
            self.avancer()
            return tok["valeur"], tok["valeur_original"]
        if apres_virgule:
            self.erreur("Un nom est attendu après la virgule // A name is expected after the comma")
        if est_mot:
            self.erreur(
                f"'{tok['valeur_original']}' est un mot réservé d'EVANA : écrivez "
                f"'{tok['valeur_original']} alias <autre nom>' // "
                f"'{tok['valeur_original']}' is an EVANA reserved word: write '{tok['valeur_original']} alias <other name>'"
            )
        self.erreur("Un nom est attendu ici // A name is expected here")

    def fin_ligne_moteur(self) -> None:
        """Fin d'une ligne de moteur, avec un message précis pour les erreurs courantes."""
        tok = self.token_courant()
        if self.tokens[self.position - 1]["ligne"] == tok["ligne"]:
            if tok["type"] == "mots_cles" and tok["valeur"] == "alias":
                self.erreur(
                    "'alias' ne se combine pas avec 'inclure <module>' : utilisez "
                    "'depuis <module> inclure <nom> alias <autre nom>' // "
                    "'alias' cannot be used with 'inclure <module>'"
                )
            if tok["type"] in ("PAREN_OUVRANT", "declaration_type"):
                self.erreur(
                    "Les types sont interdits dans une ligne de moteur : écrivez seulement le nom // "
                    "Types are not allowed in an engine line: write the name only"
                )
        self.fin_de_ligne()

    def parse_moteur_import(self) -> list[MoteurImport]:
        """`Python: inclure <module>` OU `Python: depuis <module> inclure <nom> [alias <n>], ...`"""
        if config_globale.SANS_MOTEURS:
            self.erreur(
                "Les lignes de moteur sont interdites avec sans_moteur // "
                "Engine lines are forbidden with sans_moteur"
            )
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
            self.fin_ligne_moteur()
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
        apres_virgule = False
        while True:
            nom_externe_norm, nom_externe = self.lire_nom_externe(apres_virgule)

            nom_evana: str = nom_externe_norm
            if (self.token_courant()["type"] == "mots_cles"
                    and self.token_courant()["valeur"] == "alias"):
                self.consommer("mots_cles", "alias")
                if self.token_courant()["type"] != "identifiant":
                    self.erreur("L'alias doit être un nom libre (pas un mot réservé) // The alias must be a free name (not a reserved word)")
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
                apres_virgule = True
                continue
            break

        self.fin_ligne_moteur()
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
        retour_est_liste = False
        if self.token_courant()["valeur"] == "tableau":
            retour_est_tableau = True
            self.consommer("mots_cles", "tableau")

        elif self.token_courant()["valeur"] == "liste":
            retour_est_liste = True
            self.consommer("mots_cles", "liste")
        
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
            retour_est_liste=retour_est_liste,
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
        est_liste = False
        if self.token_courant()["valeur"] == "tableau":
            est_tableau = True
            self.consommer("mots_cles", "tableau")

        elif self.token_courant()["valeur"] == "liste":
            est_liste = True
            self.consommer("mots_cles", "liste")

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
            est_liste=est_liste,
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
