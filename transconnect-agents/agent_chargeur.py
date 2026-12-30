"""Agent d'un chargeur (client A2A).

uv run python agent_chargeur.py EXP-26-00001 --budget 300
"""
import argparse
import asyncio
import os

import httpx
from a2a.client import A2ACardResolver, ClientConfig, create_client
from a2a.helpers import get_data_parts, get_message_text, new_data_message, new_text_message
from a2a.types import Role, SendMessageRequest, TaskState
from dotenv import load_dotenv

load_dotenv()


def afficher(evenement) -> None:
    if evenement.HasField("task"):
        print(f"  tâche {evenement.task.id[:8]} créée : {TaskState.Name(evenement.task.status.state)}")
    elif evenement.HasField("status_update"):
        statut = evenement.status_update.status
        print(f"  {TaskState.Name(statut.state):28} {get_message_text(statut.message, delimiter=' ')}")
    elif evenement.HasField("artifact_update"):
        artefact = evenement.artifact_update.artifact
        print(f"  artefact « {artefact.name} » : {get_data_parts(artefact.parts)[0]}")


async def suivre(client, message):
    """Envoie un message en streaming ; renvoie le dernier statut reçu."""
    dernier = None
    async for evenement in client.send_message(SendMessageRequest(message=message)):
        afficher(evenement)
        if evenement.HasField("status_update"):
            dernier = evenement.status_update
    return dernier


def devis_coherent(devis: dict, reference: str) -> bool:
    """Ne jamais croire aveuglément les données d'un autre agent."""
    prix = devis.get("prix_tnd")
    return (devis.get("reference") == reference and isinstance(prix, (int, float))
            and not isinstance(prix, bool) and prix > 0)


async def client_pour(url: str):
    http = httpx.AsyncClient(headers={"Authorization": f"Bearer {os.environ['AGENT_CLE']}"}, timeout=30)
    carte = await A2ACardResolver(http, url).get_agent_card()
    if "devis_transport" not in {c.id for c in carte.skills}:
        raise SystemExit(f"{carte.name} ne propose pas de devis de transport.")
    client = await create_client(carte, client_config=ClientConfig(streaming=True, httpx_client=http))
    return carte.name, client


async def main(reference: str, budget: float, url_agent: str) -> None:
    nom, client = await client_pour(url_agent)
    print(f"Agent contacté : {nom}")
    statut = await suivre(client, new_data_message({"reference": reference}, role=Role.ROLE_USER))
    if statut and statut.status.state == TaskState.TASK_STATE_INPUT_REQUIRED:
        devis = get_data_parts(statut.status.message.parts)[0]
        if not devis_coherent(devis, reference):
            raise SystemExit(f"Devis incohérent reçu de {nom} : {devis}")
        decision = "oui" if devis["prix_tnd"] <= budget else "non"
        print(f"Décision du chargeur ({devis['prix_tnd']} TND, budget {budget} TND) : {decision}")
        await suivre(client, new_text_message(decision, role=Role.ROLE_USER,
                                              task_id=statut.task_id, context_id=statut.context_id))
    await client.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Agent chargeur TransConnect")
    parser.add_argument("reference")
    parser.add_argument("--budget", type=float, required=True, help="Budget maximal en TND")
    parser.add_argument("--agent", default="http://127.0.0.1:9101")
    args = parser.parse_args()
    asyncio.run(main(args.reference, args.budget, args.agent))
