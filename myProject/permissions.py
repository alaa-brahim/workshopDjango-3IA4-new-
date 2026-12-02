from rest_framework import permissions


class IsChargeur(permissions.BasePermission):
    """Autorise uniquement les utilisateurs dont le rôle est « chargeur »."""
    message = "Réservé aux chargeurs."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == 'chargeur')


class IsTransporteur(permissions.BasePermission):
    """Autorise uniquement les utilisateurs dont le rôle est « transporteur »."""
    message = "Réservé aux transporteurs."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == 'transporteur')


class IsOwnerEntrepriseOrAdmin(permissions.BasePermission):
    """Accès à un objet réservé à l'entreprise propriétaire (ou à un admin).

    Le champ propriétaire est lu sur la vue (owner_field) : 'entreprise' par défaut,
    'transporteur' pour Offre.
    """
    message = "Vous n'êtes pas propriétaire de cette ressource."

    def has_object_permission(self, request, view, obj):
        if request.user.role == 'admin':  # valeur de ROLE_CHOICES (pas is_staff, pas 'administrateur')
            return True
        entreprise = getattr(request.user, 'entreprise', None)  # un utilisateur peut ne pas avoir d'entreprise
        owner_field = getattr(view, 'owner_field', 'entreprise')
        return entreprise is not None and getattr(obj, f'{owner_field}_id') == entreprise.pk
