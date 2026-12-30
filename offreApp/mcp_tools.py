from types import SimpleNamespace
from typing import Annotated

from django.core.exceptions import ValidationError
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from ExpeditionApp.models import Expedition
from myProject.mcp import mcp
from myProject.mcp_auth import entreprise_courante, utilisateur_courant
from myProject.mcp_utils import enregistrer

from .models import Offre
from .serializers import OffreSerializer


@mcp.tool()
def proposer_offre(
    reference: Annotated[str, Field(description="Référence de l'expédition")],
    vehicule_id: Annotated[int, Field(description="Un de vos véhicules (voir mes_vehicules)")],
    prix_tnd: Annotated[float, Field(description="Prix en dinars tunisiens")],
    delai_jours: Annotated[int, Field(description="Délai de livraison en jours")],
) -> dict:
    """Propose une offre sur une expédition publiée, au nom du transporteur connecté."""
    entreprise = entreprise_courante('transporteur')
    expedition = Expedition.objects.filter(reference=reference).first()
    if expedition is None:
        raise ToolError(f"Aucune expédition {reference}.")
    serializer = OffreSerializer(
        data={'expedition': expedition.pk, 'vehicule': vehicule_id,
              'prix': round(prix_tnd, 2), 'delai_jours': delai_jours},
        # OffreSerializer.validate_vehicule lit request.user
        context={'request': SimpleNamespace(user=utilisateur_courant())},
    )
    return enregistrer(serializer, transporteur=entreprise)


@mcp.tool(annotations=ToolAnnotations(destructive_hint=True))
def retirer_offre(offre_id: int) -> str:
    """Supprime une de vos offres encore à l'état proposee."""
    entreprise = entreprise_courante('transporteur')
    offre = Offre.objects.filter(pk=offre_id, transporteur=entreprise, statut='proposee').first()
    if offre is None:
        raise ToolError(f"Offre {offre_id} introuvable.")
    offre.delete()
    return f"Offre {offre_id} retirée."


@mcp.tool(annotations=ToolAnnotations(destructive_hint=True))
def accepter_offre(offre_id: int) -> dict:
    """Accepte une offre reçue sur une de vos expéditions (chargeur)."""
    entreprise = entreprise_courante('chargeur')
    offre = Offre.objects.filter(
        pk=offre_id, expedition__entreprise=entreprise,
        expedition__statut='publiee', statut='proposee').first()
    if offre is None:
        raise ToolError(f"Offre {offre_id} introuvable.")
    offre.statut = 'acceptee'
    try:
        offre.save()  # la cascade du modèle attribue l'expédition et refuse les autres offres
    except ValidationError as e:
        raise ToolError(' '.join(e.messages))
    return OffreSerializer(offre).data
