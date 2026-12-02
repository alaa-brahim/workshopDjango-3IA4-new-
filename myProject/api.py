from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.views import exception_handler as drf_exception_handler


def exception_handler(exc, context):
    """Les modèles appellent full_clean() dans save() : leurs règles métier
    deviennent un 400 lisible au lieu d'un 500."""
    if isinstance(exc, DjangoValidationError):
        exc = ValidationError(exc.message_dict if hasattr(exc, 'error_dict') else exc.messages)
    return drf_exception_handler(exc, context)


def entreprise_de(user):
    """Entreprise de l'utilisateur connecté ; 403 s'il n'en a pas encore créé."""
    entreprise = getattr(user, 'entreprise', None)  # RelatedObjectDoesNotExist hérite d'AttributeError
    if entreprise is None:
        raise PermissionDenied("Créez d'abord votre entreprise.")
    return entreprise
