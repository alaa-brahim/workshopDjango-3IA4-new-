from rest_framework import serializers
from .models import Expedition


class ExpeditionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Expedition
        fields = '__all__'
        # entreprise : déduite de l'utilisateur connecté (perform_create), jamais du corps de la requête
        read_only_fields = ['created_at', 'updated_at', 'reference', 'entreprise']
