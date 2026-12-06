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

class semantique_controle:

    def visiter_si(self, instruction: Si) -> None:
        if self.obtenir_type_expression(instruction.condition, est_condition=False) != "booleen":
            self.tables.erreur("Une condition doit toujours produire un booleen", instruction.ligne)

        self.verifier_pas_tautologie(instruction.condition)
        # Sauvegarde des états d'initialisation avant le bloc Si
        etat_initial = {nom: sym.est_initialise for nom, sym in self.tables.pile[-1].items()}

        # Visite du bloc 'alors'
        self.appel_instruction(instruction.alors)
        etat_apres_alors = {nom: sym.est_initialise for nom, sym in self.tables.pile[-1].items()}

        # Restauration pour le bloc 'sinon'
        for nom, est_init in etat_initial.items():
            self.tables.pile[-1][nom].est_initialise = est_init

        # Visite du bloc 'sinon'
        if instruction.sinon:
            self.appel_instruction(instruction.sinon)
            etat_apres_sinon = {nom: sym.est_initialise for nom, sym in self.tables.pile[-1].items()}
            
            # Intersection : Initialisé après le Si SEULEMENT si initialisé dans Alors ET Sinon
            for nom in etat_initial:
                self.tables.pile[-1][nom].est_initialise = etat_apres_alors[nom] and etat_apres_sinon[nom]
        else:
            # Sans sinon, l'initialisation dans 'alors' ne garantit rien pour la suite
            for nom, est_init in etat_initial.items():
                self.tables.pile[-1][nom].est_initialise = est_init


    def visiter_tant_que(self, instruction: TantQue) -> None:
        if self.obtenir_type_expression(instruction.condition) != "booleen":
            self.tables.erreur("La condition de la boucle 'tant que' doit toujours produire un booleen", instruction.ligne)

        self.verifier_pas_tautologie(instruction.condition)
        # Sauvegarde de l'état (la boucle pouvant s'exécuter 0 fois)
        etat_initial = {nom: sym.est_initialise for nom, sym in self.tables.pile[-1].items()}

        self.appel_instruction(instruction.corps)

        # Restauration pour la suite du programme
        for nom, est_init in etat_initial.items():
            self.tables.pile[-1][nom].est_initialise = est_init

    def visiter_pour(self, instruction: Pour) -> None:
        symbole: Symbole = self.tables.rechercher(instruction.indice.nom, instruction.ligne)
        
        if symbole.type != "entier":
            self.tables.erreur(f"L'indice de la boucle 'pour' ('{symbole.nom}') doit être de type entier, pas '{symbole.type}'. 🚫", instruction.ligne)

        if symbole.est_verrouille:
            self.tables.erreur(
                f"L'indice '{symbole.nom}' est déjà utilisé par une boucle englobante. "
                f"Utilisez un nom différent pour la boucle imbriquée // Index '{symbole.nom}' already used by an enclosing loop 🚫",
                instruction.ligne
            )

        symbole.est_initialise = True
        symbole.est_utilise = True
        symbole.est_verrouille = True
        
        type_debut = self.obtenir_type_expression(instruction.debut)
        type_fin = self.obtenir_type_expression(instruction.fin)
        type_pas = self.obtenir_type_expression(instruction.pas)

        debut = self.valeur_constante(instruction.debut)
        fin = self.valeur_constante(instruction.fin)
        pas = self.valeur_constante(instruction.pas)

        if pas is not None and pas == 0:
            self.tables.erreur("Le pas d'une boucle 'pour' ne peut pas être nul // The 'pour' loop step cannot be zero 🚫", instruction.ligne)

        if debut is not None and fin is not None:
            descendante = pas is not None and pas < 0
            if (not descendante and debut > fin) or (descendante and debut < fin):
                self.tables.erreur("Boucle 'pour' impossible : avec ce pas, la boucle ne s'exécutera jamais // Impossible 'pour' loop: with this step, the loop will never run 🚫", instruction.ligne)
        
        if type_debut != "entier" or type_fin != "entier" or type_pas != "entier":
            self.tables.erreur("Les bornes (début, fin) et le pas d'une boucle 'pour' doivent tous être de type entier. 🚫", instruction.ligne)

        self.appel_instruction(instruction.corps)
        symbole.est_verrouille = False

    def visiter_branche_cas(self, type_: str, une_branche: BrancheCas) -> None:
        type_branche = self.obtenir_type_expression(une_branche.valeur)
        
        # Interdiction stricte : un 'caractere' ne peut pas être comparé à une 'chaine' "A"
        if type_ != type_branche:
            self.tables.erreur(
                f"Incompatibilité de type dans la structure 'cas' : "
                f"l'expression cible est de type '{type_}', mais la branche propose une valeur de type '{type_branche}' 🚫",
                une_branche.ligne,
            )
    
        self.appel_instruction(une_branche.instructions)

    def visiter_cas(self, instruction: Cas) -> None:
        type_expression = self.obtenir_type_expression(instruction.expression)
        
        etat_initial = {nom: sym.est_initialise for nom, sym in self.tables.pile[-1].items()}
        etats_branches = []

        for element in instruction.branches:
            # Restauration de l'état initial avant chaque branche
            for nom, est_init in etat_initial.items():
                self.tables.pile[-1][nom].est_initialise = est_init
                
            self.visiter_branche_cas(type_expression, element)
            etats_branches.append({nom: sym.est_initialise for nom, sym in self.tables.pile[-1].items()})

        if instruction.sinon:
            for nom, est_init in etat_initial.items():
                self.tables.pile[-1][nom].est_initialise = est_init
            self.appel_instruction(instruction.sinon)
            etats_branches.append({nom: sym.est_initialise for nom, sym in self.tables.pile[-1].items()})

        # Une variable n'est initialisée que si elle l'est dans TOUTES les branches et le sinon
        for nom in etat_initial:
            self.tables.pile[-1][nom].est_initialise = all(branche[nom] for branche in etats_branches)

    def visiter_repeter(self, instruction) -> None:
        self.appel_instruction(instruction.corps)
        if self.obtenir_type_expression(instruction.condition) != "booleen" :
            self.tables.erreur("Une condition doit toujours donner un booléen.", instruction.ligne)

        self.verifier_pas_tautologie(instruction.condition)

