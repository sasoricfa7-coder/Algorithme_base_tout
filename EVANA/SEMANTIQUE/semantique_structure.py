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
from SEMANTIQUE.tables import TableSymboles
from SEMANTIQUE.symbole import Symbole

class semantique_structure:

    def visiter_fonctions(self):
        for fonction in self.ast.fonctions:
            self.tables.entrer_portee()
            self.fonction_courante = fonction

            for param in fonction.parametres:
                if param.est_tableau:
                    self.tables.declarer(
                        param.nom,
                        Symbole(param.nom, param.type, nature="tableau", nb_dimensions=1, est_initialise=True, ligne=param.ligne)
                    )

                elif param.est_liste:
                    self.tables.declarer(
                        param.nom,
                        Symbole(param.nom, param.type, nature="liste", nb_dimensions=1, est_initialise=True, ligne=param.ligne)
                    )

                else:
                    self.tables.declarer(param.nom, Symbole(param.nom, param.type, nature="parametre", est_initialise=True, ligne=param.ligne))

            self.visiter_declarations(fonction.declarations)

            self.appel_instruction(fonction.corps)

            if not fonction.corps:
                self.tables.erreur(
                    f"Le corps de la fonction {fonction.nom} est vide // The body of function {fonction.nom} is empty 🚫",
                    fonction.ligne,
                )

            if not self.verifier_chemins_retour(fonction.corps):
                self.tables.erreur(f"La fonction '{fonction.nom}' ne garantit pas de 'retourne' dans tous ses chemins d'exécution.", fonction.ligne)

            for param in fonction.parametres:
                symbole = self.tables.rechercher(param.nom, param.ligne)
                if not symbole.est_utilise:
                    self.tables.erreur(f"Le paramètre {param.nom} n'est jamais utiliser dans la fonction {fonction.nom}", param.ligne)

            self.fonction_courante = None

            self.tables.sortir_portee()

    def verifier_chemins_retour(self, instructions: list[Instruction]) -> bool:
        """Parcourt les instructions pour garantir qu'un retour est inévitable."""
        for inst in instructions:
            if isinstance(inst, Retourne):
                return True
            elif isinstance(inst, Si):
                if inst.sinon:
                    retour_alors: bool = self.verifier_chemins_retour(inst.alors)
                    retour_sinon: bool = self.verifier_chemins_retour(inst.sinon)
                    if retour_alors and retour_sinon:
                        return True

            elif isinstance(inst, Cas):
                tous_retournent: bool = True
                for branche in inst.branches:
                    if not self.verifier_chemins_retour(branche.instructions):
                        tous_retournent = False
                        break
                if tous_retournent and inst.sinon and self.verifier_chemins_retour(inst.sinon):
                    return True
        return False

    def visiter_procedures(self):
        for procedure in self.ast.procedures:

            self.tables.entrer_portee()
            self.fonction_courante = None

            for param in procedure.parametres:
                if param.est_tableau:
                    self.tables.declarer(
                        param.nom,
                        Symbole(param.nom, param.type, nature="tableau", nb_dimensions=1, est_initialise=True, ligne=param.ligne)
                    )

                elif param.est_liste:
                    self.tables.declarer(
                        param.nom,
                        Symbole(param.nom, param.type, nature="liste", nb_dimensions=1, est_initialise=True, ligne=param.ligne)
                    )

                else:
                    self.tables.declarer(param.nom, Symbole(param.nom, param.type, nature="parametre", est_initialise=True, ligne=param.ligne))
            self.visiter_declarations(procedure.declarations)

            self.appel_instruction(procedure.corps)

            if not procedure.corps:
                self.tables.erreur(
                    f"Le corps de la procédure {procedure.nom} est vide // The body of procedure {procedure.nom} is empty 🚫",
                    procedure.ligne,
                )
            for param in procedure.parametres:
                symbole = self.tables.rechercher(param.nom, param.ligne)
                if not symbole.est_utilise:
                    self.tables.erreur(f"Le paramètre {param.nom} n'est jamais utiliser dans la procedure {procedure.nom}", param.ligne)

            self.tables.sortir_portee()

    def visiter_retourne(self, instruction: Retourne) -> None:
        if self.fonction_courante is None:
            self.tables.erreur("L'instruction 'retourne' est interdite dans une procédure.", instruction.ligne)

        if self.fonction_courante.retour_est_tableau:
            type_retour_attendu: str = f"tableau {self.fonction_courante.type_retour}"
        elif self.fonction_courante.retour_est_liste:
            type_retour_attendu = f"liste {self.fonction_courante.type_retour}"
        else:
            type_retour_attendu = self.fonction_courante.type_retour
        type_retour_reel: str = self.obtenir_type_expression(instruction.valeur)

        if type_retour_attendu != type_retour_reel and not (type_retour_reel == "liste vide" and type_retour_attendu.startswith("liste ")):
            # ✅ Promotion entier -> reel au retour (comme pour les arguments)
            if not (type_retour_attendu == "reel" and type_retour_reel == "entier"):
                self.tables.erreur(f"Type de retour invalide : la fonction attend '{type_retour_attendu}', mais l'expression est de type '{type_retour_reel}'.", instruction.ligne)
