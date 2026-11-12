"""Listes de valeurs fermées. Les libellés français affichés à l'écran sont dans le frontend."""

from enum import StrEnum


class ItemCategory(StrEnum):
    FURNITURE = "furniture"
    CARDS = "cards"
    WATCH = "watch"
    OTHER = "other"


class ItemCondition(StrEnum):
    NEUF = "neuf"
    TRES_BON = "tres_bon"
    BON = "bon"
    A_NETTOYER = "a_nettoyer"
    A_RETAPISSER = "a_retapisser"
    A_REVISER = "a_reviser"


class ItemStatus(StrEnum):
    ACHETE = "achete"
    EN_PREPARATION = "en_preparation"
    CHEZ_PRESTATAIRE = "chez_prestataire"
    EN_VENTE = "en_vente"
    RESERVE = "reserve"
    VENDU = "vendu"


class PhotoKind(StrEnum):
    """Photo de la pièce, ou justificatif d'achat (capture de la conversation, reçu…)."""

    PIECE = "piece"
    JUSTIFICATIF = "justificatif"


class ExpenseType(StrEnum):
    TRANSPORT = "transport"
    NETTOYAGE = "nettoyage"
    TAPISSIER = "tapissier"
    REVISION = "revision"
    AUTHENTIFICATION = "authentification"
    PLATEFORME = "plateforme"
    AUTRE = "autre"


class ActivityType(StrEnum):
    SERVICES_BNC = "services_bnc"
    SERVICES_BIC = "services_bic"


class LeadStatus(StrEnum):
    NOUVEAU = "nouveau"
    CONTACTE = "contacte"
    ACHETE = "achete"
    IGNORE = "ignore"


class UrssafFrequency(StrEnum):
    MENSUELLE = "mensuelle"
    TRIMESTRIELLE = "trimestrielle"
