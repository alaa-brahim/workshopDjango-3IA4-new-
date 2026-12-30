from django.core.exceptions import ValidationError
from mcp.server.mcpserver.exceptions import ToolError


def enregistrer(serializer, **champs):
    """Valide puis enregistre un serializer DRF ; les erreurs deviennent des ToolError."""
    if not serializer.is_valid():
        details = "; ".join(
            f"{champ} : {' '.join(str(m) for m in messages)}"
            for champ, messages in serializer.errors.items()
        )
        raise ToolError(f"Données refusées - {details}")
    try:
        serializer.save(**champs)  # save() appelle full_clean() : règles du modèle
    except ValidationError as e:
        raise ToolError(f"Données refusées - {' '.join(e.messages)}")
    return serializer.data
