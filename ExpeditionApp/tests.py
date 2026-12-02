from datetime import date
from django.test import TestCase
from django.urls import reverse
from EntrepriseApp.models import Entreprise, Utilisateur
from .models import Expedition


class ExpeditionCRUDTests(TestCase):
    def setUp(self):
        u1 = Utilisateur.objects.create_user(username='charg', email='charg@gmail.com', password='x')
        u2 = Utilisateur.objects.create_user(username='trans', email='trans@gmail.com', password='x', role='transporteur')
        self.client.force_login(u1)  # vues protégées par LoginRequiredMixin
        self.chargeur = Entreprise.objects.create(
            raison_sociale='Chargeur SA', matricule_fiscal='1234567AAM000', type_entreprise='chargeur',
            adresse='12 rue de la Liberté, Tunis 1000', utilisateur=u1)
        self.transporteur = Entreprise.objects.create(
            raison_sociale='Trans SARL', matricule_fiscal='7654321BAM000', type_entreprise='transporteur',
            adresse='5 avenue Habib Bourguiba, Sfax 3000', utilisateur=u2)

    def data(self, **kwargs):
        d = {'ville_depart': 'Tunis', 'ville_arrivee': 'Sousse',
             'poids_kg': '150.50', 'date_souhaitee': '2026-12-01', 'description': ''}
        d.update(kwargs)
        return d

    def creer(self):
        return Expedition.objects.create(entreprise=self.chargeur, ville_depart='Tunis', ville_arrivee='Sfax',
                                         poids_kg=100, date_souhaitee=date(2026, 12, 1))

    def test_create(self):
        r = self.client.post(reverse('expeditions:ajouter'), self.data())
        exp = Expedition.objects.get()
        self.assertRedirects(r, reverse('expeditions:detail', args=[exp.reference]))
        self.assertRegex(exp.reference, r'^EXP-\d{2}-\d{5}$')

    def test_create_refuse_transporteur(self):
        """ChargeurRequisMixin : un transporteur connecté reçoit 403."""
        self.client.force_login(self.transporteur.utilisateur)
        r = self.client.post(reverse('expeditions:ajouter'), self.data())
        self.assertEqual(r.status_code, 403)
        self.assertFalse(Expedition.objects.exists())

    def test_entreprise_fixee_par_le_serveur(self):
        """Un champ 'entreprise' envoyé par le client est ignoré."""
        self.client.post(reverse('expeditions:ajouter'), self.data(entreprise=self.transporteur.pk))
        self.assertEqual(Expedition.objects.get().entreprise, self.chargeur)

    def test_autre_chargeur_404(self):
        """Section VII : un autre chargeur ne peut ni modifier ni supprimer."""
        exp = self.creer()
        u3 = Utilisateur.objects.create_user(username='autre', email='autre@gmail.com', password='x')
        Entreprise.objects.create(raison_sociale='Autre SA', matricule_fiscal='1111111CAM000',
                                  type_entreprise='chargeur', adresse='1 rue de Carthage, Tunis 1000', utilisateur=u3)
        self.client.force_login(u3)
        for name in ['expeditions:modifier', 'expeditions:supprimer']:
            r = self.client.post(reverse(name, args=[exp.reference]), self.data(ville_arrivee='Gabès'))
            self.assertEqual(r.status_code, 404, name)
        exp.refresh_from_db()
        self.assertEqual(exp.ville_arrivee, 'Sfax')

    def test_create_refuse_poids_nul(self):
        r = self.client.post(reverse('expeditions:ajouter'), self.data(poids_kg='0'))
        self.assertTrue(r.context['form'].errors['poids_kg'])

    def test_update(self):
        exp = self.creer()
        r = self.client.post(reverse('expeditions:modifier', args=[exp.reference]), self.data(ville_arrivee='Gabès'))
        self.assertRedirects(r, reverse('expeditions:detail', args=[exp.reference]))
        exp.refresh_from_db()
        self.assertEqual(exp.ville_arrivee, 'Gabès')

    def test_delete(self):
        exp = self.creer()
        self.assertEqual(self.client.get(reverse('expeditions:supprimer', args=[exp.reference])).status_code, 200)
        r = self.client.post(reverse('expeditions:supprimer', args=[exp.reference]))
        self.assertRedirects(r, reverse('expeditions:Liste'))
        self.assertFalse(Expedition.objects.exists())

    def test_pages_get(self):
        exp = self.creer()
        for url in [reverse('expeditions:Liste'), reverse('expeditions:ajouter'),
                    reverse('expeditions:detail', args=[exp.reference]),
                    reverse('expeditions:modifier', args=[exp.reference])]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_login_obligatoire(self):
        """LoginRequiredMixin : un visiteur non connecté est renvoyé vers la page de connexion."""
        self.client.logout()
        url = reverse('expeditions:ajouter')
        r = self.client.get(url)
        self.assertRedirects(r, f"{reverse('login')}?next={url}")
