from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from EntrepriseApp.mixins import TransporteurRequisMixin

from .forms import VehiculeForm
from .models import Vehicule


class VehiculesDeMonEntrepriseMixin:
    """Section VII : un véhicule d'une autre entreprise devient introuvable (404)."""
    def get_queryset(self):
        return Vehicule.objects.filter(entreprise=self.request.user.entreprise)


class VehiculeListView(ListView):
    model = Vehicule
    template_name = 'vehicules/liste.html'
    context_object_name = 'vehicules'

    def get_queryset(self):
        qs = Vehicule.objects.select_related('entreprise').order_by('-created_at')
        # ?mine=1 : lien « Mes véhicules » de la barre de navigation
        if self.request.GET.get('mine') and self.request.user.is_authenticated:
            qs = qs.filter(entreprise__utilisateur=self.request.user)
        return qs


class VehiculeCreateView(TransporteurRequisMixin, CreateView):
    model = Vehicule
    form_class = VehiculeForm
    template_name = 'vehicules/form.html'
    success_url = reverse_lazy('Vehicules:liste')

    def form_valid(self, form):
        form.instance.entreprise = self.request.user.entreprise  # jamais choisie par le client
        messages.success(self.request, "Véhicule créé avec succès.")
        return super().form_valid(form)


class VehiculeUpdateView(TransporteurRequisMixin, VehiculesDeMonEntrepriseMixin, UpdateView):
    model = Vehicule
    form_class = VehiculeForm
    template_name = 'vehicules/form.html'
    success_url = reverse_lazy('Vehicules:liste')

    def form_valid(self, form):
        messages.success(self.request, f"Véhicule {self.object.immatriculation} modifié avec succès.")
        return super().form_valid(form)


class VehiculeDeleteView(TransporteurRequisMixin, VehiculesDeMonEntrepriseMixin, DeleteView):
    model = Vehicule
    template_name = 'vehicules/confirm_delete.html'
    context_object_name = 'vehicule'
    success_url = reverse_lazy('Vehicules:liste')

    def form_valid(self, form):
        messages.success(self.request, f"Véhicule {self.object.immatriculation} supprimé.")
        return super().form_valid(form)
