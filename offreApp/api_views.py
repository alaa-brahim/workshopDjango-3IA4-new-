from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from myProject.api import entreprise_de
from myProject.permissions import IsOwnerEntrepriseOrAdmin, IsTransporteur
from .models import Offre
from .serializers import OffreSerializer


class OffreViewSet(viewsets.ModelViewSet):
    queryset = Offre.objects.all()
    serializer_class = OffreSerializer
    owner_field = 'transporteur'  # lu par IsOwnerEntrepriseOrAdmin

    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), IsTransporteur()]
        if self.action in ('update', 'partial_update', 'destroy'):
            return [IsAuthenticated(), IsOwnerEntrepriseOrAdmin()]
        return [IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        queryset = Offre.objects.all().order_by('-created_at')
        if user.role == 'admin':
            return queryset
        entreprise = getattr(user, 'entreprise', None)
        if entreprise is None:
            return queryset.none()
        if user.role == 'transporteur':
            return queryset.filter(transporteur=entreprise)
        return queryset.filter(expedition__entreprise=entreprise)  # chargeur : offres reçues

    def perform_create(self, serializer):
        serializer.save(transporteur=entreprise_de(self.request.user))
