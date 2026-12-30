from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth import login
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .mixins import est_admin
from .forms import ConnexionForm, EntrepriseForm, EntrepriseUpdateForm, InscriptionForm, MonEntrepriseForm
from .models import Entreprise, Utilisateur


def doit_creer_son_entreprise(user):
    """Vrai pour un chargeur / transporteur connecté (pas admin) qui n'a pas encore d'entreprise."""
    return (
        user.is_authenticated
        and not user.is_staff
        and user.role in ('chargeur', 'transporteur')
        and not Entreprise.objects.filter(utilisateur=user).exists()
    )


class ConnexionView(LoginView):
    """Connexion : un utilisateur sans entreprise est envoyé vers la création de son entreprise."""
    authentication_form = ConnexionForm

    def get_default_redirect_url(self):
        if doit_creer_son_entreprise(self.request.user):
            return reverse('entreprises:ajouter')
        return super().get_default_redirect_url()


class InscriptionView(CreateView):
    model = Utilisateur
    form_class = InscriptionForm
    template_name = 'registration/inscription.html'
    success_url = reverse_lazy('entreprises:ajouter')  # étape suivante : créer son entreprise

    def dispatch(self, request, *args, **kwargs):
        # Déjà connecté : pas besoin de s'inscrire
        if request.user.is_authenticated:
            return redirect('accueil')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)  # connecté directement après l'inscription
        messages.success(self.request, f"Bienvenue {self.object.username}, votre compte a été créé.")
        return response


class EntrepriseListView(ListView):
    model = Entreprise
    template_name = 'entreprises/liste.html'
    context_object_name = 'entreprises'

    def get_queryset(self):
        return Entreprise.objects.select_related('utilisateur').order_by('raison_sociale')


class EntrepriseDetailView(DetailView):
    model = Entreprise
    template_name = 'entreprises/detail.html'
    context_object_name = 'entreprise'

    def get_queryset(self):
        return Entreprise.objects.select_related('utilisateur')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['vehicules'] = self.object.vehicules.order_by('immatriculation')
        context['expeditions'] = self.object.expeditions.order_by('-created_at')
        return context


class EntrepriseCreateView(LoginRequiredMixin, CreateView):
    """- chargeur / transporteur connecté : crée SA entreprise (utilisateur et type remplis automatiquement)
    - admin : formulaire complet, choix de l'utilisateur et du type
    Connexion obligatoire (LoginRequiredMixin)."""
    model = Entreprise
    template_name = 'entreprises/form.html'

    def est_mon_entreprise(self):
        user = self.request.user
        return user.is_authenticated and not user.is_staff and user.role in ('chargeur', 'transporteur')

    def dispatch(self, request, *args, **kwargs):
        # OneToOne : un utilisateur qui a déjà son entreprise est renvoyé vers sa fiche
        if self.est_mon_entreprise():
            existante = Entreprise.objects.filter(utilisateur=request.user).first()
            if existante:
                messages.info(request, "Vous avez déjà une entreprise.")
                return redirect('entreprises:detail', existante.pk)
        return super().dispatch(request, *args, **kwargs)

    def get_form_class(self):
        return MonEntrepriseForm if self.est_mon_entreprise() else EntrepriseForm

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        if self.est_mon_entreprise():
            # Fixés AVANT la validation pour que les contrôles du modèle en tiennent compte
            kwargs['instance'] = Entreprise(utilisateur=self.request.user, type_entreprise=self.request.user.role)
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['mon_entreprise'] = self.est_mon_entreprise()
        return context

    def form_valid(self, form):
        user = self.request.user
        # Le rôle du compte suit le type choisi pour l'entreprise
        if self.est_mon_entreprise() and user.role != form.instance.type_entreprise:
            user.role = form.instance.type_entreprise
            user.save(update_fields=['role'])
        messages.success(self.request, "Entreprise créée avec succès.")
        return super().form_valid(form)

    def get_success_url(self):
        # Utilisateur qui vient de créer SON entreprise → liste des expéditions
        if self.est_mon_entreprise():
            return reverse('expeditions:Liste')
        return reverse('entreprises:detail', args=[self.object.pk])


class MonEntrepriseSeulementMixin:
    """L'entreprise d'un autre utilisateur est introuvable (404), sauf pour un admin."""
    def get_queryset(self):
        if est_admin(self.request.user):
            return Entreprise.objects.all()
        return Entreprise.objects.filter(utilisateur=self.request.user)


class EntrepriseUpdateView(LoginRequiredMixin, MonEntrepriseSeulementMixin, UpdateView):
    model = Entreprise
    form_class = EntrepriseUpdateForm
    template_name = 'entreprises/form.html'

    def form_valid(self, form):
        messages.success(self.request, f"Entreprise {self.object.raison_sociale} modifiée avec succès.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('entreprises:detail', args=[self.object.pk])


class EntrepriseDeleteView(LoginRequiredMixin, MonEntrepriseSeulementMixin, DeleteView):
    model = Entreprise
    template_name = 'entreprises/confirm_delete.html'
    context_object_name = 'entreprise'
    success_url = reverse_lazy('entreprises:liste')

    def form_valid(self, form):
        messages.success(self.request, f"Entreprise {self.object.raison_sociale} supprimée.")
        return super().form_valid(form)
