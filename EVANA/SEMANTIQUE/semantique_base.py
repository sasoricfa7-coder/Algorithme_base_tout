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

class semantique_base:

    # ✅ Lance l'analyse dès l'instanciation
    def __post_init__(self):
        self.visiter_algorithme()

    def visiter_algorithme(self) -> None:
        self.tables.entrer_portee()
        self.tables.noms_globaux.add(self.ast.nom)
        self.tables.noms_globaux.add("racine")
        self.tables.noms_globaux.add("sqrt")
        self.visiter_declarations(self.ast.declarations)
        
        # Passe 1 : Enregistrer toutes les signatures de fonctions et procédures
        for fonction in self.ast.fonctions:
            types_params: list[str] = []
            for p in fonction.parametres:
                if p.est_tableau:
                    types_params.append(f"tableau {p.type}")
                else:
                    types_params.append(p.type)
            
            if fonction.retour_est_tableau:
                type_retour = f"tableau {fonction.type_retour}"
            else:
                type_retour = fonction.type_retour
            
            self.tables.declarer(
                fonction.nom,
                Symbole(fonction.nom, type_retour, False, types_params, nature="fonction", est_initialise=True, ligne=fonction.ligne)
            )
        
        for procedure in self.ast.procedures:
            types_params: list[str] = []
            for p in procedure.parametres:
                if p.est_tableau:
                    types_params.append(f"tableau {p.type}")
                else:
                    types_params.append(p.type)
            
            self.tables.declarer(
                procedure.nom,
                Symbole(procedure.nom, "procedure", False, types_params, nature="procedure", est_initialise=True, ligne=procedure.ligne)
            )

        # Passe 2 : Analyser les corps des fonctions et procédures
        self.visiter_fonctions()
        self.visiter_procedures()
        
        # Analyse du corps principal
        self.visiter_corps()
        self.tables.sortir_portee()


    def visiter_declarations(self, declarations) -> None:
        for decl in declarations:
            if isinstance(decl, DeclarationVariable):
                self.tables.declarer(decl.nom, Symbole(decl.nom, decl.type, nature="variable", ligne=decl.ligne))

            elif isinstance(decl, DeclarationConstante):
                # ✅ Empêche l'initialisation d'une constante par un autre Identifiant
                if self.contient_identifiant(decl.valeur):
                    self.tables.erreur(f"La constante '{decl.nom}' doit être initialisée par une valeur littérale directe, pas par une autre constante ou variable.", decl.ligne)

                type_constante = self.obtenir_type_expression(decl.valeur)
                self.tables.declarer(
                    decl.nom,
                    Symbole(
                        nom=decl.nom,
                        type=type_constante,
                        est_constante=True,
                        nature="constante",
                        est_initialise=True,
                        ligne=decl.ligne,
                    )
                )

            else:
                # Gestion des tableaux (DeclarationTableau)
                dims_statiques: list[int] = []

                if decl.dimensions is None:
                    # Tableau constant initialisé par une liste d'éléments
                    nb_dim = 1
                    type_tableau = None
                    if decl.valeurs_initiales:
                        dims_statiques.append(len(decl.valeurs_initiales))
                        if dims_statiques[0] <= 1:
                            self.tables.erreur(
                                f"Un tableau de constantes doit contenir au minimum deux éléments : {decl.nom}",
                                decl.ligne,
                            )
                        # Déduction du type et validation des éléments par le sémantique
                        type_tableau = self.obtenir_type_expression(decl.valeurs_initiales[0])
                        for elem in decl.valeurs_initiales[1:]:
                            if self.obtenir_type_expression(elem) != type_tableau:
                                self.tables.erreur("Tous les éléments d'un tableau constant doivent être du même type.", elem.ligne)

                    self.tables.declarer(
                        decl.nom,
                        Symbole(
                            nom=decl.nom,
                            type=type_tableau,
                            est_constante=True,
                            nature="tableau",
                            nb_dimensions=nb_dim,
                            est_initialise=True,
                            dimensions_statiques=dims_statiques,
                            ligne=decl.ligne,
                        )
                    )
                else:
                    # Tableau standard déclaré avec des dimensions
                    nb_dim = len(decl.dimensions)
                    for dim in decl.dimensions:

                        if isinstance(dim, OperationUnaire) and dim.operateur == "-" and isinstance(dim.operande, Nombre):
                            self.tables.erreur(f"Les dimensions du tableau {decl.nom} doivent etre > 1", decl.ligne)
                    
                        if isinstance(dim, Nombre):
                            dims_statiques.append(int(dim.valeur))
                            if int(dim.valeur) <= 1:
                                self.tables.erreur(f"Les dimensions du tableau {decl.nom} doivent etre > 1", decl.ligne)

                    self.tables.declarer(
                        decl.nom,
                        Symbole(
                            nom=decl.nom,
                            type=decl.type,
                            nature="tableau",
                            nb_dimensions=nb_dim,
                            dimensions_statiques=dims_statiques,
                            ligne=decl.ligne,
                        )
                    )


    def visiter_corps(self) -> None:
        for instruction in self.ast.corps:
            self.visiter_instruction(instruction)

    def visiter_instruction(self, instruction: Instruction) -> None:
        if isinstance(instruction, Affectation):
            self.visiter_affectation(instruction)
        elif isinstance(instruction, Ecrire):
            self.visiter_ecrire(instruction)
        elif isinstance(instruction, Lire):
            self.visiter_lire(instruction)
        elif isinstance(instruction, Si):
            self.visiter_si(instruction)
        elif isinstance(instruction, TantQue):
            self.visiter_tant_que(instruction)
        elif isinstance(instruction, Pour):
            self.visiter_pour(instruction)
        elif isinstance(instruction, Cas): # ✅ Ajouté
            self.visiter_cas(instruction)
        elif isinstance(instruction, Retourne):
            self.visiter_retourne(instruction)
        elif isinstance(instruction, Repeter): # ✅ Ajouté
            self.visiter_repeter(instruction)
        elif isinstance(instruction, AppelInstruction):
            self.visiter_appel_instruction(instruction)

