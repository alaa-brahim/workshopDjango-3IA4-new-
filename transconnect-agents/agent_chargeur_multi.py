"""Appel d'offres auprès de plusieurs transporteurs.

uv run python agent_chargeur_multi.py EXP-26-00008 --budget 900 --agents http://127.0.0.1:9101 http://127.0.0.1:9102
"""
import argparse
import asyncio

from a2a.helpers import get_data_parts, new_data_message, new_text_message
from a2a.types import Role, SendMessageRequest, TaskState

from agent_chargeur import client_pour, devis_coherent


async def dernier_statut(client, message):
    dernier = None
    async for evenement in client.send_message(SendMessageRequest(message=message)):
        if evenement.HasField("status_update"):
            dernier = evenement.status_update
    return dernier


async def demander_devis(url: str, reference: str):
    """Premier tour : renvoie (nom, client, statut, devis) ou None."""
    try:
        nom, client = await client_pour(url)
        statut = await dernier_statut(
            client, new_data_message({"reference": reference}, role=Role.ROLE_USER))
    except Exception as erreur:  # un agent injoignable ne bloque pas les autres
        print(f"  {url} : injoignable ({erreur})")
        return None
    if not statut or statut.status.state != TaskState.TASK_STATE_INPUT_REQUIRED:
        print(f"  {nom} : pas de devis")
        await client.close()
        return None
    devis = get_data_parts(statut.status.message.parts)[0]
    return nom, client, statut, devis


async def repondre(offre, decision: str) -> None:
    nom, client, statut, _ = offre
    final = await dernier_statut(client, new_text_message(
        decision, role=Role.ROLE_USER, task_id=statut.task_id, context_id=statut.context_id))
    etat = TaskState.Name(final.status.state) if final else "aucun statut"
    print(f"  {nom} -> {decision} : {etat}")
    await client.close()


async def main(reference: str, budget: float, urls: list[str]) -> None:
    print(f"Appel d'offres pour {reference} (budget {budget} TND) :")
    offres = [o for o in await asyncio.gather(*(demander_devis(u, reference) for u in urls)) if o]
    valides = [o for o in offres if devis_coherent(o[3], reference)]
    for nom, _, _, devis in valides:
        print(f"  {nom} : {devis['prix_tnd']} TND en {int(devis['delai_jours'])} jours")
    dans_budget = [o for o in valides if o[3]["prix_tnd"] <= budget]
    retenu = min(dans_budget, key=lambda o: o[3]["prix_tnd"], default=None)
    # Les refus d'abord, puis l'accord : aucune tâche ne reste en input-required
    for offre in offres:
        if offre is not retenu:
            await repondre(offre, "non")
    if retenu:
        await repondre(retenu, "oui")
    print(f"Retenu : {retenu[0] if retenu else 'aucun transporteur dans le budget'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Appel d'offres TransConnect")
    parser.add_argument("reference")
    parser.add_argument("--budget", type=float, required=True)
    parser.add_argument("--agents", nargs="+", required=True)
    args = parser.parse_args()
    asyncio.run(main(args.reference, args.budget, args.agents))
