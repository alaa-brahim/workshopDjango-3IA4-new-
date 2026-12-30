<div align="center">

# TransConnect

**B2B freight marketplace built with Django**

Shippers publish expeditions · Carriers propose offers · The best offer wins

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white)
![DRF](https://img.shields.io/badge/REST%20API-DRF-A30000)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)

![TransConnect](docs/screenshots/01-home.png)

</div>

## About

TransConnect connects companies that need to ship goods with transport companies across Tunisia.

- **Shippers** publish expeditions and receive offers.
- **Carriers** manage their fleet and send offers with a vehicle, a price and a delivery time.
- **Admins** get a customised dashboard with filters, CSV export and data integrity checks.
- **REST API** at `/api/` (expeditions, vehicles, offers, companies), secured with JWT, Token, Session and Basic authentication (see [Sécurité](#sécurité)).

Each user can only edit their own data. Business rules (vehicle capacity, one active offer per carrier, automatic assignment when an offer is accepted) are enforced in the models.

## My first experience with Django

TransConnect is the first real project I built with Django. What I learned along the way:

- **The model is the heart of the app.** Rules written in `clean()` protect the data whether it comes from a form, the admin or the shell.
- **Django gives a lot for free.** The admin alone gave me search, filters, inline editing and custom actions.
- **Class-based views make sense after writing function views.** Knowing each step made the generic views easy to trust.
- **Authentication is not authorisation.** Being logged in does not mean you may edit another company's vehicle. Filtering querysets by owner fixed it.

Next step: deploying a Django app for real (PostgreSQL, environment variables, static files).

## Screenshots

| Expeditions | Offers on an expedition |
|---|---|
| ![Expeditions](docs/screenshots/09-expeditions-shipper.png) | ![Expedition detail](docs/screenshots/05-expedition-detail-carrier.png) |

| Sign up | Admin integrity dashboard |
|---|---|
| ![Sign up](docs/screenshots/03-signup.png) | ![Admin](docs/screenshots/11-admin-health-check.png) |

## Getting started

Requires Python 3.13 and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/HMotez/TransConnect-Django.git
cd TransConnect-Django
uv sync
cp .env.example .env   # then put a real SECRET_KEY in .env (never commit it)
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

Open <http://127.0.0.1:8000>, sign up as a shipper or a carrier, and create your company.

Run the tests with `uv run python manage.py test`.

## Workshop Sécurité — Partie A

Comptes de test (mots de passe non versionnés) : `chargeur_a`, `chargeur_b`, `transporteur_a`, `transporteur_b`, `admin_a`.

### Trois failles observées (étape A1, API ouverte)

| Requête anonyme | Code | Faille |
|---|---|---|
| `GET /api/expeditions/` | 200 | **Aucune authentification** : n'importe qui lit toutes les expéditions de toutes les entreprises. |
| `POST` puis `DELETE /api/expeditions/<id>/` | 201, 204 | **Aucune autorisation** : un inconnu crée, modifie et supprime des expéditions. |
| `POST` avec `"entreprise": 3` | 201 | **Le client choisit le propriétaire** : l'expédition a été publiée au nom de l'entreprise d'un autre utilisateur. |

### Matrice 401 / 403 (étape A5, rejouée avec curl et un token DRF)

| # | Compte | Requête | Attendu | Observé |
|---|---|---|---|---|
| 1 | Anonyme | `GET /api/expeditions/` | 401 | 401 |
| 2 | Token invalide | `GET` avec `Authorization: Token abc` | 401 | 401 |
| 3 | `chargeur_a` | `GET /api/expeditions/` | 200 | 200 |
| 4 | `transporteur_a` | `POST /api/expeditions/` | 403 | 403 |
| 5 | `chargeur_a` | `POST` valide (avec `"entreprise"` de B dans le corps) | 201, entreprise = A | 201, entreprise = A |
| 6 | `chargeur_a` | `PATCH` d'une expédition de `chargeur_b` | 403 | 403 |
| 7 | `chargeur_a` | `PATCH` de sa propre expédition | 200 | 200 |
| 8 | `chargeur_a` | `DELETE` de sa propre expédition | 204 | 204 |
| 9 | `admin_a` | `DELETE` d'une expédition de `chargeur_b` | 204 | 204 |
| 10 | `transporteur_a` | `DELETE` de n'importe quelle expédition | 403 | 403 |

### Questions

1. **Pourquoi 401 pour le cas 1 et 403 pour le cas 4 ?** Le cas 1 n'envoie aucune identité : l'**authentification** échoue, donc 401, avec un en-tête `WWW-Authenticate` qui dit comment s'identifier. Au cas 4, le transporteur est bien identifié, mais `IsChargeur` lui refuse l'action : c'est l'**autorisation** qui échoue, donc 403.
2. **`SessionAuthentication` en premier :** l'anonyme reçoit **403** au lieu de 401. DRF construit la réponse à partir du premier authentifieur. Or la session ne définit pas d'en-tête `WWW-Authenticate`, et DRF transforme alors le 401 en 403. L'ordre d'origine a été remis (JWT, puis Token, Session et Basic), ce qui redonne 401 avec `WWW-Authenticate: Bearer realm="api"`.
3. **Un chargeur qui passe lui-même son expédition à « livrée » :** ce n'est pas acceptable. Le statut suit un cycle de vie (publiée → attribuée → en cours → livrée), et chaque étape dépend d'un autre acteur : attribuée quand une offre est acceptée, livrée quand le transporteur l'a confirmé. Il faudrait passer `statut` en `read_only_fields` et proposer des actions dédiées (par exemple `POST /api/expeditions/{id}/annuler/`), avec les transitions autorisées vérifiées côté serveur selon le rôle.

## Sécurité

### Matrice des droits appliquée

| Ressource | Lecture | Création | Modification / suppression |
|---|---|---|---|
| Expedition | Tout utilisateur authentifié | `IsChargeur`, entreprise = celle de l'utilisateur | `IsOwnerEntrepriseOrAdmin` |
| Offre | Transporteur : ses offres · Chargeur : offres reçues · Admin : tout (`get_queryset`) | `IsTransporteur`, transporteur = son entreprise, véhicule de son entreprise | `IsOwnerEntrepriseOrAdmin` avec `owner_field = 'transporteur'` |
| Vehicule | Tout utilisateur authentifié | `IsTransporteur`, entreprise = celle de l'utilisateur | `IsOwnerEntrepriseOrAdmin` |
| Entreprise | Tout utilisateur authentifié | Non exposé (`ReadOnlyModelViewSet`, 405) | Non exposé (405) |
| `/api/expeditions/{id}/offres/` | Chargeur propriétaire ou admin | — | — |

Choix d'implémentation :
- Les champs `entreprise` et `transporteur` sont en lecture seule dans les serializers et fixés par `perform_create`. Une valeur envoyée par le client est ignorée.
- `statut` d'une offre est aussi en lecture seule : un transporteur ne peut pas « accepter » sa propre offre.
- Un utilisateur sans entreprise reçoit 403 (« Créez d'abord votre entreprise »).
- Les règles métier des modèles (`full_clean()`) renvoient 400 et non plus 500, grâce à `myProject.api.exception_handler`.
- Pour les offres, une offre hors du queryset de l'utilisateur renvoie 404 et non 403 : l'API ne révèle même pas qu'elle existe.

### Token DRF ou JWT

| Critère | Token DRF | JWT (SimpleJWT) |
|---|---|---|
| Où est-il vérifié ? | En base : une requête sur la table `authtoken_token` à chaque appel | Par la signature, calculée avec la `SECRET_KEY`, sans aucun accès à la base |
| Durée de vie | Illimitée : un seul token par utilisateur, sans expiration | Courte : access de 15 min, refresh de 1 jour |
| Comment le révoquer ? | Supprimer la ligne en base (effet immédiat) | Attendre l'expiration de l'access token. Pour le refresh, il faut une liste noire (non traitée ici) |
| Idéal pour… | Scripts internes, outils simples, un serveur qui appelle l'API | Applications mobiles, SPA, ERP de chargeurs, plusieurs serveurs sans état partagé |

**Pourquoi ne jamais mettre de secret dans un JWT ?** Le payload (`token_type`, `exp`, `iat`, `jti`, `user_id`) est seulement encodé en base64url, pas chiffré. N'importe qui qui a le jeton le décode en une ligne. La signature garantit que le contenu n'a pas été modifié : un jeton dont on change un seul caractère est refusé (401). Elle ne le rend pas confidentiel.

**Pourquoi un transporteur ne doit-il pas voir les offres de ses concurrents ?** Les offres contiennent les prix et les délais. Un transporteur qui les voit peut proposer juste en dessous du meilleur prix, ou s'entendre avec d'autres sur les prix. La mise en concurrence ne serait plus équitable, et ce sont des données commerciales confidentielles du chargeur et des concurrents.

### Résultat des tests

`uv run python manage.py test` : **43 tests OK**. Sur ce total, 30 tests de sécurité se trouvent dans `myProject/tests_api.py` :
- les 10 cas de la matrice 401/403 ;
- Basic et Token ;
- JWT : obtention, payload, jeton falsifié (401), jeton expiré (401) puis refresh (200) ;
- véhicules et offres : création, propriétaire, admin, queryset par rôle, véhicule d'un autre transporteur (400), statut non modifiable ;
- l'endpoint `/offres/` d'une expédition et l'entreprise en lecture seule.

## Author

**Moetez Hamzaoui** · [@HMotez](https://github.com/HMotez)

## Serveur MCP

Lancer avec `uv run uvicorn myProject.asgi:application` (sert le site, l'API et `/mcp`). Le serveur exige le jeton JWT d'accès de l'API.

| Nom | Type | Réservé à | Accès |
|---|---|---|---|
| `rechercher_expeditions` | outil | connecté | lecture |
| `publier_expedition` | outil | chargeur | écriture |
| `mes_expeditions`, `offres_recues` | outils | chargeur | lecture |
| `accepter_offre` | outil | chargeur propriétaire | écriture |
| `mes_vehicules` | outil | transporteur | lecture |
| `changer_disponibilite`, `proposer_offre`, `retirer_offre` | outils | transporteur | écriture |
| `transconnect://expeditions/{reference}` | ressource | connecté | lecture |
| `transconnect://entreprises/moi` | ressource | connecté avec entreprise | lecture |
| `trajets_compatibles`, `comparer_offres` | prompts | connecté | lecture |

Agents A2A : voir [transconnect-agents/README.md](transconnect-agents/README.md).
