"""Erreurs métier levées par les services. `main.py` les traduit en réponses HTTP."""


class ServiceError(Exception):
    """Erreur dont le message, en français, est destiné à l'utilisateur."""


class NotFoundError(ServiceError):
    """L'objet demandé n'existe pas, ou n'appartient pas à l'utilisateur."""


class ConflictError(ServiceError):
    """L'état actuel de l'objet interdit l'opération."""


class InvalidError(ServiceError):
    """Les données envoyées ne respectent pas une règle métier."""
