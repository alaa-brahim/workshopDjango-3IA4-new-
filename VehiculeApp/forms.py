from django import forms
from .models import Vehicule


class VehiculeForm(forms.ModelForm):
    class Meta:
        model = Vehicule
        # entreprise : fixée côté serveur à partir de request.user, jamais fournie par le client
        fields = ['immatriculation', 'type_vehicule', 'capacite_kg', 'disponible']
