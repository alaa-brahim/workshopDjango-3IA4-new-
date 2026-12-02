from django.core.validators import MinLengthValidator, RegexValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.db import models
from django.contrib.auth.models import AbstractUser, UserManager

class UtilisateurManager(UserManager):
    def create_superuser(self,username,email=None,password=None,**extra_fields):
        extra_fields.setdefault('role','admin')
        return super().create_superuser(username,email,password,**extra_fields)


def validate_email(email):
    if not email:
        raise ValidationError("L'adresse email est obligatoire.")
    if not email.lower().endswith('@gmail.com'):
        raise ValidationError("L'adresse email doit se terminer par '@gmail.com'.")

class Utilisateur(AbstractUser):

    ROLE_CHOICES=[
        ('chargeur','Chargeur'),
        ('transporteur','Transporteur'),
        ('admin','Administrateur'),
    ]
    user_id=models.CharField(max_length=8,primary_key=True,editable=False,validators=[RegexValidator(regex=r'^\d{2}user\d{2}$',message="Le user_id doit suivre le format AAuserNN")])
    email=models.EmailField(unique=True,validators=[validate_email])
    telephone=models.CharField(max_length=15,blank=True,null=True)
    role=models.CharField(max_length=20,choices=ROLE_CHOICES,default='chargeur')
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now=True)

    objects=UtilisateurManager()

    def save(self,*args,**kwargs):
        if not self.user_id:
            self.user_id=self.generer_user_id()
        super().save(*args,**kwargs)

    @classmethod
    def generer_user_id(cls):
        annee=timezone.now().strftime('%y')
        prefix=f"{annee}user"
        last_user=cls.objects.filter(user_id__startswith=prefix).order_by('user_id').last()
        compteur=int(last_user.user_id[-2:])+1 if last_user else 0
        if compteur>99:
            raise ValidationError("Le compteur a dépassé la limite de 99 utilisateurs pour cette année.")
        return f"{prefix}{compteur:02d}"

class Entreprise(models.Model):
    TYPE_CHOICES=[
        ('chargeur','Chargeur'),
        ('transporteur','Transporteur'),
    ]
    raison_sociale=models.CharField(max_length=100)
    matricule_fiscal=models.CharField(max_length=17,unique=True,validators=[RegexValidator(regex=r'^\d{7}[/ -]?[A-Za-z][/ -]?[ABDNPEabdnpe][/ -]?[MPCNEmpcne][/ -]?\d{3}$',message="Matricule fiscal invalide (ex. 1234567AAM000 ou 1234567/A/A/M/000)")])
    type_entreprise=models.CharField(max_length=20,choices=TYPE_CHOICES)
    adresse=models.TextField(validators=[MinLengthValidator(20,"Un minimum de 20 caractères pour accepter l’adresse")],verbose_name='Adresse du siège social')
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now=True)
    utilisateur=models.OneToOneField(Utilisateur,on_delete=models.CASCADE,related_name='entreprise',verbose_name='Gérant')

    def __str__(self):
        return self.raison_sociale
