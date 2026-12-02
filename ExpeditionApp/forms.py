from django import forms
from .models import Expedition


class ExpeditionForm(forms.ModelForm):
    class Meta:
        model = Expedition
        # entreprise : fixée côté serveur (request.user) / reference : générée / statut : géré par les offres
        fields = ['ville_depart', 'ville_arrivee', 'poids_kg', 'date_souhaitee', 'description']
        widgets = {
            'date_souhaitee': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'description': forms.Textarea(attrs={'rows': 3}),
        }
