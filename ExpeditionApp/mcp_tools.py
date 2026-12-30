from datetime import date
from typing import Annotated

from django.utils import timezone
from mcp.server.mcpserver.exceptions import ResourceNotFoundError, ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from myProject.mcp import mcp
from myProject.mcp_auth import entreprise_courante
from myProject.mcp_utils import enregistrer
from offreApp.serializers import OffreSerializer

from .models import Expedition
from .serializers import ExpeditionSerializer

LECTURE = ToolAnnotations(read_only_hint=True)


@mcp.tool(annotations=LECTURE)
def rechercher_expeditions(
    ville_depart: Annotated[str | None, Field(description="Ville de départ, ex. Sfax")] = None,
    ville_arrivee: Annotated[str | None, Field(description="Ville d'arrivée, ex. Tunis")] = None,
    date_min: Annotated[date | None, Field(description="Date souhaitée au plus tôt")] = None,
    date_max: Annotated[date | None, Field(description="Date souhaitée au plus tard")] = None,
    poids_max_kg: Annotated[float | None, Field(description="Poids maximal en kg", gt=0)] = None,
) -> list[dict]:
    """Recherche les expéditions publiées (au plus 20, triées par date souhaitée)."""
    qs = Expedition.objects.filter(statut='publiee').order_by('date_souhaitee')
    filtres = {
        'ville_depart__iexact': ville_depart, 'ville_arrivee__iexact': ville_arrivee,
        'date_souhaitee__gte': date_min, 'date_souhaitee__lte': date_max,
        'poids_kg__lte': poids_max_kg,
    }
    qs = qs.filter(**{cle: valeur for cle, valeur in filtres.items() if valeur is not None})
    return ExpeditionSerializer(qs[:20], many=True).data


@mcp.resource("transconnect://expeditions/{reference}", mime_type="application/json")
def fiche_expedition(reference: str) -> dict:
    """Fiche d'une expédition publiée, avec le nombre d'offres reçues."""
    expedition = Expedition.objects.filter(reference=reference, statut='publiee').first()
    if expedition is None:
        raise ResourceNotFoundError(f"Aucune expédition publiée {reference}.")
    data = dict(ExpeditionSerializer(expedition).data)
    data['nombre_offres'] = expedition.offres.count()
    return data


@mcp.prompt(title="Trajets compatibles avec mon véhicule")
def trajets_compatibles(ville_depart: str, immatriculation: str) -> str:
    """Prépare la demande du transporteur."""
    return (
        f"Je suis transporteur sur TransConnect. Trouve les expéditions au départ de {ville_depart} "
        f"cette semaine, compatibles avec mon véhicule {immatriculation}. Utilise mes_vehicules puis "
        f"rechercher_expeditions. Présente un tableau et ne propose aucune offre sans ma confirmation."
    )


@mcp.tool()
def publier_expedition(
    ville_depart: Annotated[str, Field(description="Ville de départ")],
    ville_arrivee: Annotated[str, Field(description="Ville d'arrivée")],
    poids_kg: Annotated[float, Field(description="Poids en kg")],
    date_souhaitee: Annotated[date, Field(description="Date souhaitée (AAAA-MM-JJ)")],
    description: Annotated[str, Field(description="Description de la marchandise")] = "",
) -> dict:
    """Publie une expédition au nom du chargeur connecté."""
    entreprise = entreprise_courante('chargeur')
    if date_souhaitee < timezone.localdate():
        raise ToolError("Données refusées - date_souhaitee : la date ne peut pas être dans le passé.")
    if ville_depart.strip().lower() == ville_arrivee.strip().lower():
        raise ToolError("Données refusées - ville_arrivee : elle doit être différente du départ.")
    serializer = ExpeditionSerializer(data={
        'ville_depart': ville_depart, 'ville_arrivee': ville_arrivee, 'poids_kg': poids_kg,
        'date_souhaitee': date_souhaitee.isoformat(), 'description': description,
    })
    return enregistrer(serializer, entreprise=entreprise)


@mcp.tool(annotations=LECTURE)
def mes_expeditions(
    statut: Annotated[str | None, Field(description="publiee, attribuee, en_cours, livree ou annulee")] = None,
) -> list[dict]:
    """Liste les expéditions du chargeur connecté."""
    qs = entreprise_courante('chargeur').expeditions.order_by('-created_at')
    if statut:
        qs = qs.filter(statut=statut)
    return ExpeditionSerializer(qs[:50], many=True).data


@mcp.tool(annotations=LECTURE)
def offres_recues(
    reference: Annotated[str, Field(description="Référence d'une de vos expéditions")],
) -> list[dict]:
    """Offres reçues sur une expédition du chargeur connecté, triées par prix puis délai."""
    entreprise = entreprise_courante('chargeur')
    expedition = Expedition.objects.filter(reference=reference, entreprise=entreprise).first()
    if expedition is None:
        raise ToolError(f"Expédition {reference} introuvable.")
    return OffreSerializer(expedition.offres.order_by('prix', 'delai_jours'), many=True).data


@mcp.prompt(title="Comparer les offres reçues")
def comparer_offres(reference: str) -> str:
    """Demande une comparaison des offres, sans rien accepter."""
    return (
        f"Compare les offres reçues sur l'expédition {reference} (outil offres_recues) : prix en TND, "
        f"délai et véhicule. Recommande une offre, mais n'en accepte aucune sans ma confirmation."
    )
