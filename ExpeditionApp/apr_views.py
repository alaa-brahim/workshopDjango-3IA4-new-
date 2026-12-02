from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from ExpeditionApp.models import Expedition
from ExpeditionApp.serializers import ExpeditionSerializer
from myProject.api import entreprise_de
from myProject.permissions import IsChargeur, IsOwnerEntrepriseOrAdmin
from offreApp.serializers import OffreSerializer


class ExpeditionViewSet(viewsets.ModelViewSet):
    queryset = Expedition.objects.all().order_by('-created_at')
    serializer_class = ExpeditionSerializer

    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), IsChargeur()]
        if self.action in ('update', 'partial_update', 'destroy', 'offres'):
            return [IsAuthenticated(), IsOwnerEntrepriseOrAdmin()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(entreprise=entreprise_de(self.request.user))

    @action(detail=True)
    def offres(self, request, pk=None):
        """Offres reçues sur l'expédition (prix des concurrents) : chargeur propriétaire ou admin."""
        expedition = self.get_object()  # déclenche has_object_permission
        return Response(OffreSerializer(expedition.offres.order_by('-created_at'), many=True).data)
