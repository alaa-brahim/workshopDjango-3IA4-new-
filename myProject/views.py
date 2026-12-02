from django.db.models import Sum
from django.http import HttpResponse
from django.shortcuts import render

from EntrepriseApp.models import Entreprise
from ExpeditionApp.models import Expedition
from offreApp.models import Offre
from VehiculeApp.models import Vehicule


def accueil(request):
    """Page d'accueil : présentation de la plateforme + chiffres clés réels."""
    tonnage_kg = Expedition.objects.aggregate(total=Sum('poids_kg'))['total'] or 0
    context = {
        'nb_entreprises': Entreprise.objects.count(),
        'nb_chargeurs': Entreprise.objects.filter(type_entreprise='chargeur').count(),
        'nb_transporteurs': Entreprise.objects.filter(type_entreprise='transporteur').count(),
        'nb_expeditions': Expedition.objects.count(),
        'nb_publiees': Expedition.objects.filter(statut='publiee').count(),
        'nb_vehicules': Vehicule.objects.count(),
        'nb_disponibles': Vehicule.objects.filter(disponible=True).count(),
        'nb_offres': Offre.objects.count(),
        'nb_acceptees': Offre.objects.filter(statut='acceptee').count(),
        'tonnage': float(tonnage_kg) / 1000,  # en tonnes
        'dernieres': Expedition.objects.select_related('entreprise').order_by('-created_at')[:8],
    }
    return render(request, 'home.html', context)


def homePage(request):
    return HttpResponse("welcome to home page")


def homePageWithName(request, name):
    return HttpResponse(f"welcome to home page, {name}")
