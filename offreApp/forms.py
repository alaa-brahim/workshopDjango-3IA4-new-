from django import forms
from .models import Offre


class OffreUpdateForm(forms.ModelForm):
    """Modification d'une offre : seuls le prix et le délai sont modifiables.

    - statut       : piloté par le chargeur (acceptation) et la cascade de la règle 5
    - transporteur : fixé à la création, jamais modifiable par le client
    - expedition / vehicule : changer ces champs reviendrait à créer une autre offre
    """
    class Meta:
        model = Offre
        fields = ['prix', 'delai_jours']
