from django.db.models import Q
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin


class TransporteurRequisMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Anonyme → page de connexion ; connecté mais pas transporteur → 403."""
    def test_func(self):
        # getattr : un utilisateur sans entreprise n'a pas d'attribut 'entreprise'
        entreprise = getattr(self.request.user, 'entreprise', None)
        return entreprise is not None and entreprise.type_entreprise == 'transporteur'


class ChargeurRequisMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Anonyme → page de connexion ; connecté mais pas chargeur → 403."""
    def test_func(self):
        entreprise = getattr(self.request.user, 'entreprise', None)
        return entreprise is not None and entreprise.type_entreprise == 'chargeur'


def est_admin(user):
    return user.is_staff or user.role == 'admin'


def offres_visibles(user, offres):
    """Admin : tout ; sinon les offres de son entreprise ou reçues sur ses expéditions."""
    if not user.is_authenticated:
        return offres.none()
    if est_admin(user):
        return offres
    return offres.filter(
        Q(transporteur__utilisateur=user) | Q(expedition__entreprise__utilisateur=user)
    )
