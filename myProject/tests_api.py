"""Tests de sécurité de l'API (workshop Sécurisation, matrice des droits)."""
import base64
from datetime import date, timedelta
from unittest import mock

from django.utils import timezone

from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from EntrepriseApp.models import Entreprise, Utilisateur
from ExpeditionApp.models import Expedition
from offreApp.models import Offre
from VehiculeApp.models import Vehicule

ADRESSE = '12 rue de la Liberté, Tunis 1000'
MDP = 'Mdp-de-test-42'


class SecuriteAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        def compte(username, role, type_entreprise=None, matricule=None):
            u = Utilisateur.objects.create_user(username=username, email=f'{username}@gmail.com', password=MDP, role=role)
            if type_entreprise:
                Entreprise.objects.create(raison_sociale=f'Entreprise {username}', matricule_fiscal=matricule,
                                          type_entreprise=type_entreprise, adresse=ADRESSE, utilisateur=u)
            return u

        cls.chargeur_a = compte('chargeur_a', 'chargeur', 'chargeur', '1111111AAM001')
        cls.chargeur_b = compte('chargeur_b', 'chargeur', 'chargeur', '2222222AAM002')
        cls.transporteur_a = compte('transporteur_a', 'transporteur', 'transporteur', '3333333AAM003')
        cls.transporteur_b = compte('transporteur_b', 'transporteur', 'transporteur', '4444444AAM004')
        cls.admin_a = compte('admin_a', 'admin')

        cls.ent_a, cls.ent_b = cls.chargeur_a.entreprise, cls.chargeur_b.entreprise
        cls.trans_a, cls.trans_b = cls.transporteur_a.entreprise, cls.transporteur_b.entreprise
        cls.vehicule_a = Vehicule.objects.create(immatriculation='100TU1000', type_vehicule='fourgon', capacite_kg=3000, entreprise=cls.trans_a)
        cls.vehicule_b = Vehicule.objects.create(immatriculation='200TU2000', type_vehicule='fourgon', capacite_kg=3000, entreprise=cls.trans_b)

    def setUp(self):
        self.exp_a = self.expedition(self.ent_a)
        self.exp_b = self.expedition(self.ent_b)

    @staticmethod
    def expedition(entreprise):
        return Expedition.objects.create(entreprise=entreprise, ville_depart='Tunis', ville_arrivee='Sfax',
                                         poids_kg=100, date_souhaitee=date(2026, 12, 1))

    @staticmethod
    def payload(**kw):
        return {'ville_depart': 'Sousse', 'ville_arrivee': 'Tunis', 'poids_kg': '100.00',
                'date_souhaitee': '2026-11-25', 'description': 'Expédition de test', **kw}

    def url(self, ressource, obj=None, suffixe=''):
        return f'/api/{ressource}/' + (f'{obj.pk}/' if obj else '') + suffixe

    # --- Partie A : matrice 401 / 403 sur Expedition (étape A5) ---

    def test_01_anonyme_401(self):
        self.assertEqual(self.client.get(self.url('expeditions')).status_code, 401)

    def test_02_token_invalide_401(self):
        self.client.credentials(HTTP_AUTHORIZATION='Token abc')
        self.assertEqual(self.client.get(self.url('expeditions')).status_code, 401)

    def test_03_chargeur_lecture_200(self):
        self.client.force_authenticate(self.chargeur_a)
        self.assertEqual(self.client.get(self.url('expeditions')).status_code, 200)

    def test_04_transporteur_post_403(self):
        self.client.force_authenticate(self.transporteur_a)
        self.assertEqual(self.client.post(self.url('expeditions'), self.payload(), format='json').status_code, 403)

    def test_05_chargeur_post_201_entreprise_forcee(self):
        """A4 : l'entreprise envoyée par le client (B) est ignorée, l'expédition appartient à A."""
        self.client.force_authenticate(self.chargeur_a)
        r = self.client.post(self.url('expeditions'), self.payload(entreprise=self.ent_b.pk), format='json')
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data['entreprise'], self.ent_a.pk)

    def test_06_patch_expedition_autre_chargeur_403(self):
        self.client.force_authenticate(self.chargeur_a)
        self.assertEqual(self.client.patch(self.url('expeditions', self.exp_b), {'ville_arrivee': 'Gabès'}).status_code, 403)

    def test_07_patch_propre_expedition_200(self):
        self.client.force_authenticate(self.chargeur_a)
        self.assertEqual(self.client.patch(self.url('expeditions', self.exp_a), {'ville_arrivee': 'Gabès'}).status_code, 200)

    def test_08_delete_propre_expedition_204(self):
        self.client.force_authenticate(self.chargeur_a)
        self.assertEqual(self.client.delete(self.url('expeditions', self.exp_a)).status_code, 204)

    def test_09_admin_delete_204(self):
        self.client.force_authenticate(self.admin_a)
        self.assertEqual(self.client.delete(self.url('expeditions', self.exp_b)).status_code, 204)

    def test_10_transporteur_delete_403(self):
        self.client.force_authenticate(self.transporteur_a)
        self.assertEqual(self.client.delete(self.url('expeditions', self.exp_a)).status_code, 403)

    def test_basic_et_token_drf(self):
        self.client.credentials(HTTP_AUTHORIZATION='Basic ' + base64.b64encode(f'chargeur_a:{MDP}'.encode()).decode())
        self.assertEqual(self.client.get(self.url('expeditions')).status_code, 200)
        r = self.client.post('/api/auth/token/', {'username': 'chargeur_a', 'password': MDP}, format='json')
        self.assertEqual(r.data['token'], Token.objects.get(user=self.chargeur_a).key)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {r.data['token']}")
        self.assertEqual(self.client.get(self.url('expeditions')).status_code, 200)

    def test_chargeur_sans_entreprise_403(self):
        sans = Utilisateur.objects.create_user(username='sans', email='sans@gmail.com', password=MDP, role='chargeur')
        self.client.force_authenticate(sans)
        self.assertEqual(self.client.post(self.url('expeditions'), self.payload(), format='json').status_code, 403)

    # --- Partie B1 : JWT ---

    def jwt(self, username='chargeur_a'):
        r = self.client.post('/api/auth/jwt/', {'username': username, 'password': MDP}, format='json')
        self.assertEqual(r.status_code, 200)
        return r.data

    def test_jwt_obtenir_et_appeler(self):
        jetons = self.jwt()
        self.assertEqual(set(jetons), {'access', 'refresh'})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {jetons['access']}")
        self.assertEqual(self.client.get(self.url('expeditions')).status_code, 200)

    def test_jwt_payload(self):
        import jwt
        payload = jwt.decode(self.jwt()['access'], options={'verify_signature': False})
        self.assertEqual(payload['user_id'], self.chargeur_a.user_id)
        self.assertEqual(payload['token_type'], 'access')
        self.assertIn('exp', payload)

    def test_jwt_falsifie_401(self):
        access = self.jwt()['access']
        falsifie = access[:-2] + ('A' if access[-2] != 'A' else 'B') + access[-1]
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {falsifie}')
        self.assertEqual(self.client.get(self.url('expeditions')).status_code, 401)

    def test_jwt_expire_puis_refresh(self):
        jetons = self.jwt()
        from rest_framework_simplejwt.settings import api_settings
        # Simule « attendre plus de 15 minutes » sans dormir dans le test.
        with mock.patch('rest_framework_simplejwt.tokens.aware_utcnow',
                        return_value=timezone.now() + api_settings.ACCESS_TOKEN_LIFETIME + timedelta(seconds=1)):
            self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {jetons['access']}")
            self.assertEqual(self.client.get(self.url('expeditions')).status_code, 401)
        self.client.credentials()
        r = self.client.post('/api/auth/jwt/refresh/', {'refresh': jetons['refresh']}, format='json')
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")
        self.assertEqual(self.client.get(self.url('expeditions')).status_code, 200)

    # --- Partie B2 a) : Vehicule ---

    def vehicule_payload(self, **kw):
        return {'immatriculation': '999TU9999', 'type_vehicule': 'fourgon', 'capacite_kg': 2000, **kw}

    def test_vehicule_creation_transporteur_entreprise_forcee(self):
        self.client.force_authenticate(self.transporteur_a)
        r = self.client.post(self.url('vehicules'), self.vehicule_payload(entreprise=self.trans_b.pk), format='json')
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data['entreprise'], self.trans_a.pk)

    def test_vehicule_creation_chargeur_403(self):
        self.client.force_authenticate(self.chargeur_a)
        self.assertEqual(self.client.post(self.url('vehicules'), self.vehicule_payload(), format='json').status_code, 403)

    def test_vehicule_modif_autre_transporteur_403_proprietaire_200_admin_204(self):
        self.client.force_authenticate(self.transporteur_a)
        self.assertEqual(self.client.patch(self.url('vehicules', self.vehicule_b), {'capacite_kg': 1}).status_code, 403)
        self.client.force_authenticate(self.transporteur_b)
        self.assertEqual(self.client.patch(self.url('vehicules', self.vehicule_b), {'capacite_kg': 2500}).status_code, 200)
        self.client.force_authenticate(self.admin_a)
        self.assertEqual(self.client.delete(self.url('vehicules', self.vehicule_b)).status_code, 204)

    def test_vehicule_lecture_tout_authentifie(self):
        self.client.force_authenticate(self.chargeur_a)
        self.assertEqual(self.client.get(self.url('vehicules')).status_code, 200)

    # --- Partie B2 b) : Offre ---

    def offre(self, transporteur, vehicule, expedition):
        return Offre.objects.create(prix=500, delai_jours=3, transporteur=transporteur, vehicule=vehicule, expedition=expedition)

    def test_offre_creation_transporteur_forcee(self):
        self.client.force_authenticate(self.transporteur_a)
        r = self.client.post(self.url('offres'), {'prix': '450.00', 'delai_jours': 2, 'expedition': self.exp_a.pk,
                                                  'vehicule': self.vehicule_a.pk, 'transporteur': self.trans_b.pk}, format='json')
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data['transporteur'], self.trans_a.pk)

    def test_offre_vehicule_d_un_autre_400(self):
        self.client.force_authenticate(self.transporteur_a)
        r = self.client.post(self.url('offres'), {'prix': '450.00', 'delai_jours': 2, 'expedition': self.exp_a.pk,
                                                  'vehicule': self.vehicule_b.pk}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('vehicule', r.data)

    def test_offre_regle_metier_400_et_non_500(self):
        """Une règle du modèle (doublon d'offre proposée) remonte en 400 grâce à l'exception handler."""
        self.offre(self.trans_a, self.vehicule_a, self.exp_a)
        self.client.force_authenticate(self.transporteur_a)
        r = self.client.post(self.url('offres'), {'prix': '450.00', 'delai_jours': 2, 'expedition': self.exp_a.pk,
                                                  'vehicule': self.vehicule_a.pk}, format='json')
        self.assertEqual(r.status_code, 400)

    def test_offre_creation_chargeur_403(self):
        self.client.force_authenticate(self.chargeur_a)
        r = self.client.post(self.url('offres'), {'prix': '1', 'delai_jours': 1, 'expedition': self.exp_a.pk,
                                                  'vehicule': self.vehicule_a.pk}, format='json')
        self.assertEqual(r.status_code, 403)

    def test_offre_queryset_par_role(self):
        o_a = self.offre(self.trans_a, self.vehicule_a, self.exp_a)
        o_b = self.offre(self.trans_b, self.vehicule_b, self.exp_b)
        attendu = {self.transporteur_a: {o_a.pk}, self.chargeur_a: {o_a.pk}, self.chargeur_b: {o_b.pk},
                   self.admin_a: {o_a.pk, o_b.pk}}
        for user, ids in attendu.items():
            self.client.force_authenticate(user)
            self.assertEqual({o['id'] for o in self.client.get(self.url('offres')).data}, ids, user.username)

    def test_offre_modif_autre_transporteur_404_proprietaire_200(self):
        o_b = self.offre(self.trans_b, self.vehicule_b, self.exp_b)
        self.client.force_authenticate(self.transporteur_a)  # hors de son queryset : 404, l'offre n'existe pas pour lui
        self.assertEqual(self.client.patch(self.url('offres', o_b), {'prix': '1.00'}).status_code, 404)
        self.client.force_authenticate(self.transporteur_b)
        self.assertEqual(self.client.patch(self.url('offres', o_b), {'prix': '400.00'}).status_code, 200)

    def test_offre_chargeur_ne_peut_pas_modifier_403(self):
        o_a = self.offre(self.trans_a, self.vehicule_a, self.exp_a)
        self.client.force_authenticate(self.chargeur_a)  # la voit (offre reçue) mais n'en est pas propriétaire
        self.assertEqual(self.client.patch(self.url('offres', o_a), {'prix': '1.00'}).status_code, 403)

    def test_offre_statut_non_modifiable_par_transporteur(self):
        o_a = self.offre(self.trans_a, self.vehicule_a, self.exp_a)
        self.client.force_authenticate(self.transporteur_a)
        self.client.patch(self.url('offres', o_a), {'statut': 'acceptee'})
        o_a.refresh_from_db()
        self.assertEqual(o_a.statut, 'proposee')

    # --- Partie B2 c) : /api/expeditions/{id}/offres/ ---

    def test_offres_d_une_expedition(self):
        self.offre(self.trans_a, self.vehicule_a, self.exp_a)
        self.offre(self.trans_b, self.vehicule_b, self.exp_a)
        url = self.url('expeditions', self.exp_a, 'offres/')
        for user, code in [(self.chargeur_a, 200), (self.admin_a, 200), (self.chargeur_b, 403), (self.transporteur_a, 403)]:
            self.client.force_authenticate(user)
            self.assertEqual(self.client.get(url).status_code, code, user.username)
        self.client.force_authenticate(self.chargeur_a)
        self.assertEqual(len(self.client.get(url).data), 2)

    # --- Entreprise : lecture seule ---

    def test_entreprise_lecture_seule(self):
        self.client.force_authenticate(self.chargeur_a)
        self.assertEqual(self.client.get(self.url('entreprises')).status_code, 200)
        self.assertEqual(self.client.post(self.url('entreprises'), {}).status_code, 405)
        self.assertEqual(self.client.delete(self.url('entreprises', self.ent_a)).status_code, 405)
