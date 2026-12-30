from datetime import date, timedelta

from django.test import TestCase
from django.urls import reverse

from EntrepriseApp.models import Entreprise, Utilisateur
from ExpeditionApp.models import Expedition
from offreApp.models import Offre
from VehiculeApp.models import Vehicule


class ProprieteDesVuesTests(TestCase):
    def setUp(self):
        def compte(nom, role, matricule):
            user = Utilisateur.objects.create_user(
                username=nom, email=f'{nom}@gmail.com', password='Zq9!longpass#', role=role)
            entreprise = Entreprise.objects.create(
                utilisateur=user, raison_sociale=nom, matricule_fiscal=matricule,
                type_entreprise=role, adresse='Une adresse assez longue, Tunis')
            return user, entreprise

        _, chargeur = compte('chargeur', 'chargeur', '1111111ABM000')
        self.auteur, self.entreprise = compte('auteur', 'transporteur', '2222222ABM000')
        self.intrus, _ = compte('intrus', 'transporteur', '3333333ABM000')
        vehicule = Vehicule.objects.create(
            immatriculation='1TUN1', type_vehicule='camionnette', capacite_kg=1500,
            entreprise=self.entreprise)
        self.expedition = Expedition.objects.create(
            ville_depart='Sfax', ville_arrivee='Tunis', poids_kg=800,
            date_souhaitee=date.today() + timedelta(5), entreprise=chargeur)
        self.offre = Offre.objects.create(
            expedition=self.expedition, vehicule=vehicule, transporteur=self.entreprise,
            prix=100, delai_jours=2)

    def test_un_concurrent_ne_voit_ni_ne_modifie_rien(self):
        self.client.force_login(self.intrus)
        for nom in ('offres:detail', 'offres:modifier', 'offres:supprimer'):
            self.assertEqual(self.client.get(reverse(nom, args=[self.offre.pk])).status_code, 404, nom)
        for nom in ('entreprises:modifier', 'entreprises:supprimer'):
            self.assertEqual(self.client.post(reverse(nom, args=[self.entreprise.pk])).status_code, 404, nom)
        self.assertEqual(list(self.client.get(reverse('offres:liste')).context['offres']), [])
        detail = self.client.get(reverse('expeditions:detail', args=[self.expedition.reference]))
        self.assertEqual(list(detail.context['offres']), [])

    def test_l_auteur_garde_l_acces(self):
        self.client.force_login(self.auteur)
        for nom, pk in (('offres:modifier', self.offre.pk), ('entreprises:modifier', self.entreprise.pk)):
            self.assertEqual(self.client.get(reverse(nom, args=[pk])).status_code, 200, nom)
