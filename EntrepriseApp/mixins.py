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
