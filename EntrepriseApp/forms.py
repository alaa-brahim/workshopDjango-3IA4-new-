from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import Entreprise, Utilisateur


class InscriptionForm(UserCreationForm):
    """Inscription publique : le rôle 'admin' n'est pas proposé (réservé à createsuperuser)."""
    role = forms.ChoiceField(
        choices=[('chargeur', 'Chargeur'), ('transporteur', 'Transporteur')],
        initial='chargeur',
        label="Type de compte",
    )
    error_messages = {'password_mismatch': "Les deux mots de passe ne correspondent pas."}

    class Meta(UserCreationForm.Meta):
        model = Utilisateur
        fields = ['username', 'email', 'telephone', 'role']
        labels = {
            'username': "Nom d'utilisateur",
            'email': 'Email',
            'telephone': 'Téléphone',
        }
        help_texts = {
            'username': "",
            'email': "Doit se terminer par @gmail.com.",
        }
        widgets = {
            'username': forms.TextInput(attrs={'placeholder': 'ex. transport_sfax', 'autocomplete': 'username'}),
            'email': forms.EmailInput(attrs={'placeholder': 'nom@gmail.com', 'autocomplete': 'email'}),
            'telephone': forms.TextInput(attrs={'placeholder': '+216 20 000 000', 'autocomplete': 'tel'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].label = "Mot de passe"
        self.fields['password1'].help_text = "8 caractères minimum, pas uniquement des chiffres."
        self.fields['password1'].widget.attrs.update({'placeholder': '8 caractères minimum', 'autocomplete': 'new-password'})
        self.fields['password2'].label = "Confirmation"
        self.fields['password2'].help_text = ""
        self.fields['password2'].widget.attrs.update({'placeholder': 'Retapez le mot de passe', 'autocomplete': 'new-password'})


class ConnexionForm(AuthenticationForm):
    """Formulaire de connexion en français."""
    error_messages = {
        'invalid_login': "Nom d'utilisateur ou mot de passe incorrect.",
        'inactive': "Ce compte est désactivé.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = "Nom d'utilisateur"
        self.fields['username'].widget.attrs.update({'placeholder': "Votre nom d'utilisateur"})
        self.fields['password'].label = "Mot de passe"
        self.fields['password'].widget.attrs.update({'placeholder': 'Votre mot de passe'})


class EntrepriseForm(forms.ModelForm):
    """Création : tous les champs métier, liste explicite (jamais '__all__')."""
    class Meta:
        model = Entreprise
        fields = ['raison_sociale', 'matricule_fiscal', 'type_entreprise', 'adresse', 'utilisateur']
        widgets = {'adresse': forms.Textarea(attrs={'rows': 1})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # OneToOne : ne proposer que les utilisateurs qui n'ont pas encore d'entreprise
        self.fields['utilisateur'].queryset = Utilisateur.objects.filter(entreprise__isnull=True).order_by('username')


class MonEntrepriseForm(forms.ModelForm):
    """Création par l'utilisateur connecté de SA propre entreprise.

    - type_entreprise : prérempli avec le rôle choisi à l'inscription
    - utilisateur (gérant) : affiché mais verrouillé sur l'utilisateur connecté
      (disabled=True → Django ignore toute valeur envoyée et garde celle de l'instance)
    """
    class Meta:
        model = Entreprise
        fields = ['raison_sociale', 'matricule_fiscal', 'type_entreprise', 'utilisateur', 'adresse']
        labels = {
            'raison_sociale': 'Raison sociale',
            'matricule_fiscal': 'Matricule fiscal',
            'type_entreprise': "Type d'entreprise",
            'utilisateur': 'Gérant',
            'adresse': 'Adresse du siège social',
        }
        widgets = {
            'raison_sociale': forms.TextInput(attrs={'placeholder': 'ex. Trans Sfax SARL'}),
            'matricule_fiscal': forms.TextInput(attrs={'placeholder': 'ex. 1234567AAM000'}),
            'adresse': forms.TextInput(attrs={'placeholder': 'Rue, ville, code postal (20 caractères minimum)'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        gerant = self.instance.utilisateur
        self.fields['utilisateur'].queryset = Utilisateur.objects.filter(pk=gerant.pk)
        self.fields['utilisateur'].disabled = True
        self.fields['utilisateur'].empty_label = None
        self.fields['type_entreprise'].choices = Entreprise.TYPE_CHOICES  # sans l'option vide "---------"


class EntrepriseUpdateForm(forms.ModelForm):
    """Modification : type_entreprise et utilisateur ne sont plus modifiables.

    - type_entreprise : passer un transporteur en chargeur casserait ses véhicules et ses offres
    - utilisateur     : clé d'appartenance, fixée à la création
    """
    class Meta:
        model = Entreprise
        fields = ['raison_sociale', 'matricule_fiscal', 'adresse']
        widgets = {'adresse': forms.Textarea(attrs={'rows': 1})}
