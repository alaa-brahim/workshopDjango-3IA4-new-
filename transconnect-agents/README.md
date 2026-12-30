# Agents A2A TransConnect

A2A entre les agents, MCP (avec JWT) entre un agent transporteur et TransConnect.

## Lancement (PowerShell)

Terminal 1, à la racine du projet :

```powershell
uv run uvicorn myProject.asgi:application --port 8000
```

Terminal 2 (Sahel Transport) puis terminal 3 (Cap Bon), dans `transconnect-agents` après `uv sync` :

```powershell
$env:TRANSCONNECT_REFRESH_TOKEN = (Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/auth/jwt/ -ContentType "application/json" -Body '{"username":"transporteur_a","password":"MOTDEPASSE"}').refresh
$env:AGENT_CLE = "une-cle-longue"
uv run python agent_transporteur.py
```

Pour Cap Bon : compte `transporteur_b`, puis ajouter `$env:AGENT_NOM="Cap Bon Logistique"; $env:AGENT_PORT="9102"; $env:AGENT_TARIF_KG="0.08"`.

Terminal 4 (chargeur), avec la même `AGENT_CLE` :

```powershell
uv run python agent_chargeur.py EXP-26-00001 --budget 300
uv run python agent_chargeur_multi.py EXP-26-00008 --budget 900 --agents http://127.0.0.1:9101 http://127.0.0.1:9102
```

Utiliser des références d'expéditions publiées dans votre base.

## Questions, partie 1

1. L'agent ne reçoit qu'un jeton `refresh` de durée limitée : le mot de passe donnerait un accès permanent.
2. La tâche et le devis sont perdus : `InMemoryTaskStore` et `devis_en_attente` sont en mémoire.
3. Seulement `lire_reference` ; le protocole A2A ne change pas.
4. `failed`, avec « TransConnect est injoignable ».

## Questions, partie 2

1. La carte sert à découvrir l'agent et le schéma d'authentification avant d'appeler `/a2a`.
2. Non : il faudrait une clé ou un jeton par chargeur.
3. Le middleware refuse la requête avant que le SDK ne la traite, pour toutes les routes `/a2a`.
