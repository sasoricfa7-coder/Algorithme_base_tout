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

from UTILS.environnement import Environnement
from TYPES_CREER.__parseur import *
from MOTEURS import MOTEURS

class Interpreteur_Appels:

    def executer_appel_instruction(self, inst):
        # V1 : appel de moteur externe en instruction
        if inst.nom in self.moteurs_noms:
            m = self.moteurs_noms[inst.nom]
            moteur = MOTEURS[m.moteur]
            args_eval = [self.evaluer_expression(arg) for arg in inst.arguments]
            args_moteur = [moteur.vers_moteur(a) for a in args_eval]
            try:
                fonction = moteur.charger(m.module_original, m.nom_externe)
                resultat = fonction(*args_moteur)
            except (Exception, SystemExit) as e:
                moteur.erreur(e, inst.ligne)
            # Instruction : le retour n'est pas utilisé
            return

        if inst.nom in BIBLIOTHEQUE_LISTES and inst.nom not in self.procedures:
            nat = BIBLIOTHEQUE_LISTES[inst.nom]
            arguments = [self.evaluer_expression(arg) for arg in inst.arguments]

            # Si la liste contient des réels, un entier qu'on y range devient un réel
            if self.tout_type[inst.arguments[0].nom] == "liste reel":
                for position, attendu in enumerate(nat.arguments):
                    if attendu == "element" and isinstance(arguments[position], int) and not isinstance(arguments[position], bool):
                        arguments[position] = float(arguments[position])

            try:
                nat.fonction(*arguments)
            except ErreurNative as e:
                self.gestion_erreur(str(e), inst.ligne)
            return
            
        if inst.nom in BIBLIOTHEQUE and inst.nom not in self.procedures:
            nat = BIBLIOTHEQUE[inst.nom]
            arguments = [self.evaluer_expression(arg) for arg in inst.arguments]
            try:
                nat.fonction(*arguments)
            except ErreurNative as e:
                self.gestion_erreur(str(e), inst.ligne)
            return

        procedure: Procedure = self.procedures[inst.nom]
        arguments = [self.evaluer_expression(arg) for arg in inst.arguments]

        ancien_env = self.env_courant
        anciens_types = dict(self.tout_type)
        env_proc = Environnement(parent=None)
        self.env_courant = env_proc

        for parametre, arg in zip(procedure.parametres, arguments):
            if (
                (parametre.est_tableau or parametre.est_liste) and isinstance(arg, list)
            ):
                arg = self.copie_profonde(arg)
                self.tout_type[parametre.nom] = ("tableau " if parametre.est_tableau else "liste " if parametre.est_liste else "") + parametre.type

            if parametre.type == "reel" and isinstance(arg, int) and not isinstance(arg, bool):
                arg = float(arg)
            self.env_courant.definir(parametre.nom, arg)

        for decl in procedure.declarations:
            self.executer_instruction(decl)

        for sub_inst in procedure.corps:
            self.executer_instruction(sub_inst)

        self.tout_type = anciens_types
        self.env_courant = ancien_env
