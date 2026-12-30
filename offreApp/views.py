from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ValidationError
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from EntrepriseApp.mixins import TransporteurRequisMixin, est_admin, offres_visibles
from ExpeditionApp.models import Expedition
from VehiculeApp.models import Vehicule

from .forms import OffreUpdateForm
from .models import Offre


class MesOffresModifiablesMixin:
    """Seul le transporteur auteur (ou un admin) touche à une offre encore 'proposee'."""
    def get_queryset(self):
        user = self.request.user
        if est_admin(user):
            return Offre.objects.all()
        return Offre.objects.filter(transporteur__utilisateur=user, statut='proposee')


class OffreListView(LoginRequiredMixin, ListView):
    model = Offre
    template_name = 'offres/liste.html'
    context_object_name = 'offres'

    def get_queryset(self):
        return offres_visibles(
            self.request.user,
            Offre.objects
            .select_related('expedition', 'transporteur', 'vehicule')
            .order_by('-created_at'),
        )



class OffreDetailView(LoginRequiredMixin, DetailView):
    model = Offre
    template_name = 'offres/detail.html'
    context_object_name = 'offre'

    def get_queryset(self):
        return offres_visibles(
            self.request.user,
            Offre.objects.select_related('expedition', 'transporteur', 'vehicule'),
        )


class OffreCreateView(TransporteurRequisMixin, CreateView):
    """CreateView corrigée (section VI) : jamais fields = '__all__'."""
    model = Offre
    fields = ['expedition', 'vehicule', 'prix', 'delai_jours']  # transporteur et statut retirés
    template_name = 'offres/form.html'

    def get_entreprise_courante(self):
        # Déduite de l'utilisateur connecté, jamais demandée au client
        return self.request.user.entreprise

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        # Ne proposer que les expéditions encore ouvertes aux offres
        form.fields['expedition'].queryset = Expedition.objects.filter(statut='publiee')
        # Ne proposer que les véhicules disponibles de l'entreprise courante
        form.fields['vehicule'].queryset = Vehicule.objects.filter(
            entreprise=self.get_entreprise_courante(), disponible=True
        )
        return form

    def get_initial(self):
        # Pré-remplissage depuis ?expedition=<id> (jamais utilisé pour la validation)
        initial = super().get_initial()
        expedition_id = self.request.GET.get('expedition')
        if expedition_id:
            initial['expedition'] = expedition_id
        return initial

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['entreprise'] = self.get_entreprise_courante()
        return context

    def form_valid(self, form):
        # transporteur : fixé côté serveur à partir de request.user
        form.instance.transporteur = self.get_entreprise_courante()
        # statut : jamais exposé → valeur par défaut du modèle ('proposee')
        try:
            response = super().form_valid(form)
        except ValidationError as e:
            # Règles métier (doublon, capacité...) levées par full_clean() dans save()
            form.add_error(None, e.messages)
            return self.form_invalid(form)
        messages.success(self.request, "Offre proposée avec succès.")
        return response

    def get_success_url(self):
        return reverse('expeditions:detail', kwargs={'reference': self.object.expedition.reference})


class OffreUpdateView(LoginRequiredMixin, MesOffresModifiablesMixin, UpdateView):
    model = Offre
    form_class = OffreUpdateForm
    template_name = 'offres/form.html'

    def form_valid(self, form):
        try:
            response = super().form_valid(form)
        except ValidationError as e:
            form.add_error(None, e.messages)
            return self.form_invalid(form)
        messages.success(self.request, "Offre modifiée avec succès.")
        return response

    def get_success_url(self):
        return reverse('offres:detail', args=[self.object.pk])


class OffreDeleteView(LoginRequiredMixin, MesOffresModifiablesMixin, DeleteView):
    model = Offre
    template_name = 'offres/confirm_delete.html'
    context_object_name = 'offre'
    success_url = reverse_lazy('offres:liste')

    def form_valid(self, form):
        messages.success(self.request, "Offre supprimée.")
        return super().form_valid(form)
