from django.test import TestCase
from django.urls import reverse

from EntrepriseApp.models import Entreprise, Utilisateur
from .models import Vehicule


class VehiculeAppartenanceTests(TestCase):
    def transporteur(self, nom, matricule):
        u = Utilisateur.objects.create_user(username=nom, email=f'{nom}@gmail.com', password='x', role='transporteur')
        e = Entreprise.objects.create(raison_sociale=f'{nom} SARL', matricule_fiscal=matricule, type_entreprise='transporteur',
                                      adresse='5 avenue Habib Bourguiba, Sfax 3000', utilisateur=u)
        return u, e

    def setUp(self):
        self.ua, self.a = self.transporteur('transa', '1234567AAM000')
        self.ub, self.b = self.transporteur('transb', '7654321BAM000')
        self.vb = Vehicule.objects.create(immatriculation='123TU4567', type_vehicule='fourgon',
                                          capacite_kg=3000, entreprise=self.b)

    def data(self, **kw):
        return {'immatriculation': '999TU9999', 'type_vehicule': 'fourgon', 'capacite_kg': 2000, 'disponible': 'on', **kw}

    def test_create_entreprise_fixee_par_le_serveur(self):
        self.client.force_login(self.ua)
        self.client.post(reverse('Vehicules:create'), self.data(entreprise=self.b.pk))
        self.assertEqual(Vehicule.objects.get(immatriculation='999TU9999').entreprise, self.a)

    def test_autre_transporteur_404(self):
        self.client.force_login(self.ua)
        self.assertEqual(self.client.post(reverse('Vehicules:update', args=[self.vb.pk]),
                                          self.data(immatriculation='123TU4567', capacite_kg=1)).status_code, 404)
        self.assertEqual(self.client.post(reverse('Vehicules:delete', args=[self.vb.pk])).status_code, 404)
        self.assertTrue(Vehicule.objects.filter(pk=self.vb.pk, capacite_kg=3000).exists())

    def test_proprietaire_peut_modifier(self):
        self.client.force_login(self.ub)
        r = self.client.post(reverse('Vehicules:update', args=[self.vb.pk]), self.data(immatriculation='123TU4567'))
        self.assertRedirects(r, reverse('Vehicules:liste'))

    def test_offre_ajouter_sans_parametre(self):
        """OffreCreateView : plus d'entreprise_id dans l'URL ; chargeur/anonyme refusés."""
        self.client.force_login(self.ua)
        self.assertEqual(self.client.get(reverse('offres:ajouter')).status_code, 200)
        self.client.logout()
        self.assertEqual(self.client.get(reverse('offres:ajouter')).status_code, 302)
