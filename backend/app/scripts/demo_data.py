"""Stock, ventes et relevés fictifs de la démonstration (`seed_demo.py`).

Les dates sont en jours avant le lancement ; les montants en euros.
"""
# ruff: noqa: E501

from app.models.enums import ExpenseType, ItemCategory, ItemCondition, ItemStatus

FURNITURE, CARDS, WATCH = ItemCategory.FURNITURE, ItemCategory.CARDS, ItemCategory.WATCH

# fmt: off
# (titre, catégorie, marque, modèle, état, prix d'achat, jours depuis l'achat, canal, vendeur)
PIECES = [
    ("Fauteuil Togo 1 place cognac", FURNITURE, "Ligne Roset", "Togo", ItemCondition.TRES_BON, 650, 62, "leboncoin", "M. Garnier"),
    ("Chaise Eames DSW blanche", FURNITURE, "Vitra", "Eames Plastic Chair", ItemCondition.BON, 45, 58, "leboncoin", "Mme Roux"),
    ("Lampe Panthella opaline", FURNITURE, "Louis Poulsen", "Panthella", ItemCondition.TRES_BON, 180, 55, "brocante", None),
    ("Table Tulip ovale marbre", FURNITURE, "Knoll", "Tulip", ItemCondition.BON, 900, 45, "particulier", "M. Lefèvre"),
    ("Fauteuil Wassily cuir noir", FURNITURE, "Knoll", "Wassily", ItemCondition.A_RETAPISSER, 380, 40, "enchères", None),
    ("Étagère String Pocket", FURNITURE, "String", "Pocket", ItemCondition.BON, 120, 38, "leboncoin", "Mme Petit"),
    ("Dracaufeu holo Set de base", CARDS, "Pokémon", "Set de base", ItemCondition.TRES_BON, 320, 50, "particulier", None),
    ("Display Évolutions Prismatiques", CARDS, "Pokémon", "Évolutions Prismatiques", ItemCondition.NEUF, 210, 30, "vinted", None),
    ("Seiko SKX007", WATCH, "Seiko", "SKX007", ItemCondition.A_REVISER, 230, 44, "leboncoin", "M. Bernard"),
    ("Omega Seamaster 300M", WATCH, "Omega", "Seamaster 300M", ItemCondition.TRES_BON, 1450, 64, "particulier", "M. Girard"),
]

# titre : (statut, prix cible, prix affiché, jours depuis la mise en vente) ; sinon « en vente »
LISTINGS = {
    "Table Tulip ovale marbre": (ItemStatus.EN_VENTE, 2100, 1900, 36),
    "Fauteuil Wassily cuir noir": (ItemStatus.CHEZ_PRESTATAIRE, 1300, None, None),
    "Display Évolutions Prismatiques": (ItemStatus.EN_VENTE, 320, 290, 20),
    "Omega Seamaster 300M": (ItemStatus.EN_VENTE, 2400, 2300, 58),
}

# titre : [(type, montant, jours)]
EXPENSES = {
    "Fauteuil Togo 1 place cognac": [(ExpenseType.NETTOYAGE, 60, 60), (ExpenseType.TRANSPORT, 40, 62)],
    "Table Tulip ovale marbre": [(ExpenseType.TRANSPORT, 80, 45)],
    "Fauteuil Wassily cuir noir": [(ExpenseType.TAPISSIER, 350, 30)],
    "Seiko SKX007": [(ExpenseType.REVISION, 60, 40)],
    "Dracaufeu holo Set de base": [(ExpenseType.AUTHENTIFICATION, 25, 48)],
}

# titre : (prix, jours, canal, port facturé, commission, port payé)
SALES = {
    "Fauteuil Togo 1 place cognac": (1250, 41, "Selency", 0, 150, 0),
    "Chaise Eames DSW blanche": (110, 50, "leboncoin", 0, 0, 0),
    "Lampe Panthella opaline": (420, 27, "Instagram", 0, 0, 0),
    "Étagère String Pocket": (260, 14, "leboncoin", 0, 0, 0),
    "Dracaufeu holo Set de base": (540, 32, "Cardmarket", 8, 27, 8),
    "Seiko SKX007": (420, 2, "eBay", 15, 50, 12),
}

# (marque, modèle, état, prix, jours, source, vente constatée)
REFERENCES = [
    ("Ligne Roset", "Togo", ItemCondition.BON, 980, 70, "leboncoin", False),
    ("Ligne Roset", "Togo", ItemCondition.TRES_BON, 1250, 41, "Selency", True),
    ("Ligne Roset", "Togo", ItemCondition.TRES_BON, 1400, 20, "Selency", False),
    ("Ligne Roset", "Togo", ItemCondition.BON, 1100, 12, "leboncoin", True),
    ("Omega", "Seamaster 300M", ItemCondition.TRES_BON, 2200, 50, "Chrono24", False),
    ("Omega", "Seamaster 300M", ItemCondition.TRES_BON, 2450, 25, "eBay", True),
    ("Omega", "Seamaster 300M", ItemCondition.NEUF, 2600, 9, "Chrono24", False),
    ("Knoll", "Tulip", ItemCondition.BON, 2000, 15, "Selency", False),
]

# Prestations de services (BNC) : (jours, montant)
SERVICE_REVENUES = [(35, 2400), (5, 3100)]
# fmt: on
