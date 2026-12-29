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
from MOTEURS import MOTEURS
from UTILS.utils import sans_accents

class semantique_base:

    # ✅ Lance l'analyse dès l'instanciation
    def __post_init__(self):

        self.moteurs_noms: dict[str, MoteurImport] = {}
        self.moteurs_utilises: set[str] = set()
        self.moteurs_importes: set[str] = set()           # noms importés via "depuis"
        self.modules_entiers: dict[str, tuple[set[str], int]] = {}  # module → (noms, ligne) pour la règle Go
        self.modules_importes: dict[str, list[str]] = {}  # module → noms importés via "inclure"
    
        self._dispatch = {
            Affectation: self.visiter_affectation,
            Ecrire: self.visiter_ecrire,
            Lire: self.visiter_lire,
            Si: self.visiter_si,
            TantQue: self.visiter_tant_que,
            Pour: self.visiter_pour,
            Cas: self.visiter_cas,
            Retourne: self.visiter_retourne,
            Repeter: self.visiter_repeter,
            AppelInstruction: self.visiter_appel_instruction,
        }
        self.visiter_algorithme()

    def visiter_algorithme(self) -> None:
        self.tables.entrer_portee()
        self.tables.noms_globaux.add(self.ast.nom)

        # V1 : traiter les lignes de moteur
        for m in self.ast.moteurs:
            self._traiter_moteur(m)
        
        self.visiter_declarations(self.ast.declarations)
        
        # Passe 1 : Enregistrer toutes les signatures de fonctions et procédures
        for fonction in self.ast.fonctions:
            types_params: list[str] = []
            for p in fonction.parametres:
                if p.est_tableau:
                    types_params.append(f"tableau {p.type}")
                elif p.est_liste:
                    types_params.append(f"liste {p.type}")
                else:
                    types_params.append(p.type)
            
            if fonction.retour_est_tableau:
                type_retour = f"tableau {fonction.type_retour}"
            elif fonction.retour_est_liste:
                type_retour = f"liste {fonction.type_retour}"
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
                elif p.est_liste:
                    types_params.append(f"liste {p.type}")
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
        if not self.ast.corps:
            self.tables.erreur(
                f"Le corps de l'Algorithme {self.ast.nom_original} est vide // The body of Algorithm {self.ast.nom_original} is empty 🚫",
                self.ast.ligne,
            )
        self.visiter_corps()

        self.verifier_inutile()
        # ✅ V4.3 : règle Go — tout import doit être utilisé
        for nom in self.moteurs_importes:
            if nom not in self.moteurs_utilises:
                self.tables.erreur(
                    f"Le nom '{nom}' est importé mais jamais utilisé 🚫",
                    self.moteurs_noms[nom].ligne,
                )

        # ✅ Règle Go pour un module entier : au moins un de ses noms doit servir
        for module, (cles, ligne) in self.modules_entiers.items():
            if not (cles & self.moteurs_utilises):
                self.tables.erreur(
                    f"Le module '{module}' est inclus mais aucun de ses noms n'est utilisé 🚫 // "
                    f"Module '{module}' is included but none of its names is used",
                    ligne,
                )

        self.tables.sortir_portee()

    def _traiter_moteur(self, m: MoteurImport) -> None:
        """Enregistre un nom (ou tous les noms d'un module) importé d'un moteur."""
        if m.moteur not in MOTEURS:
            disponibles = ", ".join(MOTEURS.keys())
            self.tables.erreur(
                f"Moteur '{m.moteur_original}' inconnu (moteurs disponibles : {disponibles}) // Unknown engine '{m.moteur_original}'",
                m.ligne,
            )
        moteur = MOTEURS[m.moteur]

        if m.est_module_entier:
            uniques, ambigus = moteur.noms_resolus(m.module_original)
            if not moteur.module_existe(m.module_original):
                self.tables.erreur(
                    f"Module '{m.module_original}' introuvable // Module '{m.module_original}' not found",
                    m.ligne,
                )
            if not uniques and not ambigus:
                self.tables.erreur(
                    f"Le module '{m.module_original}' ne contient aucun nom utilisable // Module '{m.module_original}' has no usable name",
                    m.ligne,
                )
            for cle, originaux in ambigus.items():
                self.tables.noms_ambigus[cle] = (m.module_original, originaux)

            cles_module: set[str] = set()
            self.modules_entiers[m.module_original] = (cles_module, m.ligne)
            for cle, nom in uniques.items():
                if cle in NATIFS:
                    continue
                if cle in self.tables.noms_globaux:
                    self.tables.erreur(
                        f"Le nom '{nom}' (du module '{m.module_original}') entre en collision. "
                        f"Utilisez 'depuis {m.module_original} inclure {nom}' ou renommez votre variable.",
                        m.ligne,
                    )
                self.tables.noms_globaux.add(cle)
                self.tables.noms_moteurs[cle] = m.module_original
                cles_module.add(cle)
                self.moteurs_noms[cle] = MoteurImport(
                    moteur=m.moteur,
                    module=m.module,
                    nom_externe=nom,
                    nom_evana=cle,
                    parametres=[],
                    retour="inconnu",
                    est_fonction=True,
                    est_module_entier=False,
                    ligne=m.ligne,
                    moteur_original=m.moteur_original,
                    module_original=m.module_original,
                )
            return
        # Forme 2 : un seul nom
        if not moteur.module_existe(m.module_original):
            self.tables.erreur(
                f"Module '{m.module_original}' introuvable // Module '{m.module_original}' not found",
                m.ligne,
            )
        if not moteur.existe(m.module_original, m.nom_externe):
            self.tables.erreur(
                f"Le nom '{m.nom_externe}' n'existe pas dans le module '{m.module_original}' // "
                f"Name '{m.nom_externe}' does not exist in module '{m.module_original}'",
                m.ligne,
            )

        # ✅ Refus explicite : alias vers un natif
        if m.nom_evana in NATIFS and m.nom_externe != m.nom_evana:
            self.tables.erreur(
                f"Le nom '{m.nom_evana}' est réservé par le langage. Choisissez un autre alias. // "
                f"'{m.nom_evana}' is reserved by the language. Choose another alias.",
                m.ligne,
            )

        # ✅ Natif importé explicitement : la ligne est inutile (le natif répond déjà)
        if m.nom_evana in NATIFS:
            self.tables.erreur(
                f"'{m.nom_evana}' est déjà natif dans EVANA : cette ligne est inutile // "
                f"'{m.nom_evana}' is already built into EVANA: this line is useless",
                m.ligne,
            )

        if m.nom_evana in self.tables.noms_globaux:
            self.tables.erreur(
                f"Le nom '{m.nom_evana}' est déjà pris (collision avec "
                f"l'algorithme, une fonction, une procédure, ou un autre nom de moteur)",
                m.ligne,
            )

        self.tables.noms_globaux.add(m.nom_evana)
        self.tables.noms_moteurs[m.nom_evana] = m.module_original
        self.moteurs_noms[m.nom_evana] = m
        self.moteurs_importes.add(m.nom_evana)  # V4.3
        return

    def nom_identifiant_dans(self, expr) -> str:
        """Retourne le nom du premier identifiant trouvé dans expr, ou "".   """
        if isinstance(expr, Identifiant):
            return expr.nom_original
        if isinstance(expr, OperationBinaire):
            return self.nom_identifiant_dans(expr.gauche) or self.nom_identifiant_dans(expr.droite)
        if isinstance(expr, OperationUnaire):
            return self.nom_identifiant_dans(expr.operande)
        return ""

    def visiter_declarations(self, declarations) -> None:
        for decl in declarations:
            if isinstance(decl, DeclarationVariable):
                self.tables.declarer(decl.nom, Symbole(decl.nom, decl.type, nature="variable", ligne=decl.ligne))

            elif isinstance(decl, DeclarationConstante):
                # ✅ Empêche l'initialisation d'une constante par un autre Identifiant

                fautif = self.nom_identifiant_dans(decl.valeur)
                if fautif:
                    self.tables.erreur(
                        f"La constante '{decl.nom}' doit être initialisée par une valeur littérale directe, pas '{fautif}'",
                        decl.ligne,
                    )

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

            elif isinstance(decl, DeclarationListe):
                if decl.type is None:
                    if decl.valeurs_initiales:
                        dims_statiques = len(decl.valeurs_initiales)
                        if dims_statiques <= 1:
                            self.tables.erreur(
                                f"Une liste de constantes doit contenir au minimum deux éléments : {decl.nom}",
                                decl.ligne,
                            )

                        for element in decl.valeurs_initiales:
                            fautif = self.nom_identifiant_dans(element)
                            if fautif:
                                self.tables.erreur(
                                    f"{decl.nom} ne doit contenir que des valeurs litterrales remplacer {fautif}",
                                    decl.ligne,
                                )

                        # Déduction du type et validation des éléments par le sémantique
                        type_liste = self.obtenir_type_expression(decl.valeurs_initiales[0])

                        for elem in decl.valeurs_initiales[1:]:
                            if self.obtenir_type_expression(elem) != type_liste:
                                self.tables.erreur("Tous les éléments d'une liste constant doivent être du même type.", elem.ligne)

                        self.tables.declarer(
                            decl.nom,
                            Symbole(
                                nom=decl.nom,
                                type=type_liste,
                                est_constante=True,
                                nature="liste",
                                nb_dimensions=1,
                                est_initialise=True,
                                ligne=decl.ligne,
                            )
                        )
                    else:
                        self.tables.erreur(
                            f"{decl.nom} etant une constante doit obliagtoirement avoir des valeurs initiales",
                            decl.ligne,
                        )
                    
                else:
                    self.tables.declarer(
                        decl.nom,
                        Symbole(
                            decl.nom,
                            type=decl.type,
                            nature="liste",
                            nb_dimensions=1,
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

                        for element in decl.valeurs_initiales:
                            fautif = self.nom_identifiant_dans(element)
                            if fautif:
                                self.tables.erreur(
                                    f"{decl.nom} ne doit contenir que des valeurs litterrales remplacer {fautif}",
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
                        self.tables.erreur(
                            f"{decl.nom} etant une constante doit obliagtoirement avoir des valeurs initiales",
                            decl.ligne,
                        )
                else:
                    # Tableau standard déclaré avec des dimensions
                    nb_dim = len(decl.dimensions)
                    for dim in decl.dimensions:

                        if isinstance(dim, OperationUnaire) and dim.operateur == "-" and isinstance(dim.operande, Nombre):
                            self.tables.erreur(f"Le tableau '{decl.nom}' ne peut pas avoir une taille négative (-{dim.operande.valeur}) // The array '{decl.nom}' cannot have a negative size (-{dim.operande.valeur}) 🚫", decl.ligne)
                    
                        if isinstance(dim, Nombre):
                            dims_statiques.append(int(dim.valeur))
                            if int(dim.valeur) == 1:
                                self.tables.erreur(f"Le tableau '{decl.nom}' a une seule case : un tableau doit en avoir au moins 2 par dimension. Pour une seule valeur, déclarez une variable simple ('{decl.nom}: type') // The array '{decl.nom}' has a single cell: an array needs at least 2 per dimension. For a single value, declare a plain variable ('{decl.nom}: type') 🚫", decl.ligne)
                            elif int(dim.valeur) <= 0:
                                self.tables.erreur(f"Le tableau '{decl.nom}' ne peut pas avoir {int(dim.valeur)} case : la taille doit être au moins 2 // The array '{decl.nom}' cannot have {int(dim.valeur)} cells: the size must be at least 2 🚫", decl.ligne)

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
        methode = self._dispatch.get(type(instruction))
        if methode is None:
            self.tables.erreur(f"Instruction inconnue : {type(instruction).__name__}", instruction.ligne)
        methode(instruction)
