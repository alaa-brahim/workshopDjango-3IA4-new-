from rest_framework import serializers
from .models import Offre


class OffreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Offre
        fields = '__all__'
        # transporteur : déduit de l'utilisateur ; statut : piloté par le chargeur (acceptation), pas par le transporteur
        read_only_fields = ['created_at', 'updated_at', 'date_proposition', 'transporteur', 'statut']

    def validate_vehicule(self, vehicule):
        """Le véhicule doit appartenir à l'entreprise de l'utilisateur connecté (pas à un champ fourni par le client)."""
        user = self.context['request'].user
        if user.role != 'admin' and vehicule.entreprise_id != getattr(getattr(user, 'entreprise', None), 'pk', None):
            raise serializers.ValidationError("Ce véhicule n'appartient pas à votre entreprise.")
        return vehicule
