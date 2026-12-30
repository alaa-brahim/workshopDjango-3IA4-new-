from myProject.mcp import mcp
from myProject.mcp_auth import entreprise_courante

from .serializers import EntrepriseSerializer


@mcp.resource("transconnect://entreprises/moi", mime_type="application/json")
def mon_entreprise() -> dict:
    """Fiche de l'entreprise connectée, sans le compte gérant."""
    return EntrepriseSerializer(entreprise_courante()).data
