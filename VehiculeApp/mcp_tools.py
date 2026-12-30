from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from myProject.mcp import mcp
from myProject.mcp_auth import entreprise_courante

from .models import Vehicule
from .serializers import VehiculeSerializer


@mcp.tool(annotations=ToolAnnotations(read_only_hint=True))
def mes_vehicules() -> list[dict]:
    """Liste les véhicules de l'entreprise connectée (transporteur)."""
    entreprise = entreprise_courante('transporteur')
    return VehiculeSerializer(entreprise.vehicules.order_by('immatriculation'), many=True).data


@mcp.tool(annotations=ToolAnnotations(idempotent_hint=True))
def changer_disponibilite(vehicule_id: int, disponible: bool) -> dict:
    """Rend un de vos véhicules disponible ou indisponible."""
    entreprise = entreprise_courante('transporteur')
    try:
        # Filtrer sur l'entreprise : l'identifiant choisi par le LLM n'autorise rien
        vehicule = Vehicule.objects.get(pk=vehicule_id, entreprise=entreprise)
    except Vehicule.DoesNotExist:
        raise ToolError(f"Véhicule {vehicule_id} introuvable.")
    vehicule.disponible = disponible
    vehicule.save(update_fields=['disponible', 'updated_at'])
    return VehiculeSerializer(vehicule).data
