from datetime import timedelta

from django.contrib import admin
from django.db.models import Count
from django.template.response import TemplateResponse
from django.urls import path
from django.utils import timezone


class TransConnectAdminSite(admin.AdminSite):
    """Site admin TransConnect : ajoute la page /admin/health-check/ via get_urls()."""

    index_template = 'admin/transconnect_index.html'

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path('health-check/', self.admin_view(self.health_check_view), name='health-check'),
        ]
        # Nos URLs passent avant celles de l'admin (sinon 'health-check/' serait lu comme un app_label)
        return custom + urls

    def health_check_view(self, request):
        # Imports locaux : les modèles ne sont pas encore chargés quand ce module est importé
        from EntrepriseApp.models import Entreprise
        from ExpeditionApp.models import Expedition
        from VehiculeApp.models import Vehicule
        from offreApp.models import Offre

        # 1. Offres orphelines
        offres_proposees_orphelines = (
            Offre.objects
            .filter(statut='proposee')
            .exclude(expedition__statut='publiee')
            .select_related('expedition', 'transporteur')
        )
        offres_acceptees_orphelines = (
            Offre.objects
            .filter(statut='acceptee', expedition__statut__in=['publiee', 'annulee'])
            .select_related('expedition', 'transporteur')
        )

        # 2. Expéditions bloquées : publiées depuis plus de 7 jours
        limite = timezone.now() - timedelta(days=7)
        expeditions_bloquees = (
            Expedition.objects
            .filter(statut='publiee', created_at__lt=limite)
            .select_related('entreprise')
        )

        # 3. Transporteurs sans flotte
        transporteurs_sans_flotte = (
            Entreprise.objects
            .filter(type_entreprise='transporteur')
            .annotate(nb_vehicules=Count('vehicules'))
            .filter(nb_vehicules=0)
        )

        # 4. Véhicules disponibles mais engagés sur une offre acceptée d'une expédition non terminée
        vehicules_incoherents = (
            Vehicule.objects
            .filter(disponible=True,
                    offres__statut='acceptee',
                    offres__expedition__statut__in=['attribuee', 'en_cours'])
            .select_related('entreprise')
            .distinct()
        )

        # 5. Doublons : plusieurs offres 'proposee' d'une même entreprise sur une même expédition
        doublons = (
            Offre.objects
            .filter(statut='proposee')
            .values('expedition__reference', 'transporteur__raison_sociale')
            .annotate(nb_offres=Count('id'))
            .filter(nb_offres__gt=1)
            .order_by('expedition__reference')
        )

        controles = [
            {
                'titre': '1a. Offres « proposée » sur une expédition qui n\'est plus publiée',
                'regle': 'Règle 3 : une expédition n\'accepte des offres que tant qu\'elle est publiée.',
                'colonnes': ['Offre', 'Expédition', 'Statut expédition', 'Transporteur'],
                'lignes': [[o.pk, o.expedition.reference, o.expedition.get_statut_display(), o.transporteur.raison_sociale]
                           for o in offres_proposees_orphelines],
            },
            {
                'titre': '1b. Offres « acceptée » sur une expédition encore publiée ou annulée',
                'regle': 'Règle 5 : accepter une offre attribue l\'expédition.',
                'colonnes': ['Offre', 'Expédition', 'Statut expédition', 'Transporteur'],
                'lignes': [[o.pk, o.expedition.reference, o.expedition.get_statut_display(), o.transporteur.raison_sociale]
                           for o in offres_acceptees_orphelines],
            },
            {
                'titre': '2. Expéditions bloquées (publiées depuis plus de 7 jours)',
                'regle': 'Suivi opérationnel : une expédition doit trouver un transporteur.',
                'colonnes': ['Expédition', 'Chargeur', 'Publiée le'],
                'lignes': [[e.reference, e.entreprise.raison_sociale, e.created_at.strftime('%d/%m/%Y')]
                           for e in expeditions_bloquees],
            },
            {
                'titre': '3. Transporteurs sans flotte',
                'regle': 'Un véhicule appartient à un transporteur, une offre exige un véhicule.',
                'colonnes': ['Entreprise', 'Matricule fiscal'],
                'lignes': [[e.raison_sociale, e.matricule_fiscal] for e in transporteurs_sans_flotte],
            },
            {
                'titre': '4. Véhicules « disponibles » mais engagés sur une offre acceptée',
                'regle': 'Un véhicule assigné à une expédition en cours n\'est pas disponible.',
                'colonnes': ['Véhicule', 'Transporteur'],
                'lignes': [[v.immatriculation, v.entreprise.raison_sociale] for v in vehicules_incoherents],
            },
            {
                'titre': '5. Doublons de proposition',
                'regle': 'Règle 4 : une seule offre « proposée » active par entreprise et par expédition.',
                'colonnes': ['Expédition', 'Transporteur', 'Nombre d\'offres proposées'],
                'lignes': [[d['expedition__reference'], d['transporteur__raison_sociale'], d['nb_offres']]
                           for d in doublons],
            },
        ]

        context = {
            **self.each_context(request),
            'title': 'Contrôle d\'intégrité',
            'controles': controles,
            'nb_anomalies': sum(len(c['lignes']) for c in controles),
            'genere_le': timezone.now(),
        }
        return TemplateResponse(request, 'admin/health_check.html', context)
