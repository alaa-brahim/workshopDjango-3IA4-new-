from django.shortcuts import get_object_or_404, render
from django.contrib import messages
from django.urls import reverse, reverse_lazy
from EntrepriseApp.mixins import ChargeurRequisMixin, offres_visibles
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView
from ExpeditionApp.models import Expedition
from .forms import ExpeditionForm
from .models import Expedition
# Create your views here.
""""
def liste_expeditions(request):
    expeditions = (
        Expedition.objects
        .filter(statut='publiee')
        .select_related('entreprise')
        .order_by('-created_at')
        )
    return render(request, 'expeditions/liste.html', {'expeditions': expeditions})
"""
class ExpeditionListView(ListView):
    model = Expedition
    template_name = 'expeditions/liste.html'
    context_object_name = 'expeditions'

    def get_queryset(self):
        return (
            Expedition.objects
            .filter(statut='publiee')
            .select_related('entreprise')
            .order_by('-created_at')
        )
  





"""
def detail_expedition(request, reference):
    expedition = get_object_or_404(Expedition, reference=reference)
    offres = (
        expedition.offres
        .select_related('transporteur', 'vehicule')
        .order_by('-date_proposition')
    )
    return render(request,'expeditions/detail.html',{'expedition': expedition, 'offres': offres},
)

"""


class ExpeditionDetailView(DetailView):
    model = Expedition
    template_name = 'expeditions/detail.html'
    context_object_name = 'expedition'
    slug_field = 'reference'
    slug_url_kwarg = 'reference'
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['offres'] = offres_visibles(
            self.request.user,
            self.object.offres.select_related('transporteur', 'vehicule'),
        )
        return context


class ExpeditionsDeMonEntrepriseMixin:
    """Section VII : une expédition d'une autre entreprise devient introuvable (404)."""
    def get_queryset(self):
        return Expedition.objects.filter(entreprise=self.request.user.entreprise)


class ExpeditionCreateView(ChargeurRequisMixin, CreateView):
    model = Expedition
    form_class = ExpeditionForm
    template_name = 'expeditions/form.html'

    def form_valid(self, form):
        form.instance.entreprise = self.request.user.entreprise  # jamais choisie par le client
        messages.success(self.request, "Expédition créée avec succès.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('expeditions:detail', args=[self.object.reference])


class ExpeditionUpdateView(ChargeurRequisMixin, ExpeditionsDeMonEntrepriseMixin, UpdateView):
    model = Expedition
    form_class = ExpeditionForm
    template_name = 'expeditions/form.html'
    slug_field = 'reference'
    slug_url_kwarg = 'reference'

    def form_valid(self, form):
        messages.success(self.request, "Expédition modifiée avec succès.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('expeditions:detail', args=[self.object.reference])


class ExpeditionDeleteView(ChargeurRequisMixin, ExpeditionsDeMonEntrepriseMixin, DeleteView):
    model = Expedition
    template_name = 'expeditions/confirm_delete.html'
    context_object_name = 'expedition'
    slug_field = 'reference'
    slug_url_kwarg = 'reference'
    success_url = reverse_lazy('expeditions:Liste')

    def form_valid(self, form):
        messages.success(self.request, f"Expédition {self.object.reference} supprimée.")
        return super().form_valid(form)