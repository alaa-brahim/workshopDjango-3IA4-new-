from decimal import Decimal
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models

class Expedition(models.Model):
    STATUT_CHOICES=[
        ('publiee','Publiée'),
        ('attribuee','Attribuée'),
        ('en_cours','En cours'),
        ('livree','Livrée'),
        ('annulee','Annulée'),
    ]
    reference=models.CharField(max_length=12,unique=True,editable=False,validators=[RegexValidator(regex=r'^EXP-\d{2}-\d{5}$',message="La référence doit suivre le format EXP-AA-NNNNN")])
    ville_depart=models.CharField(max_length=50)
    ville_arrivee=models.CharField(max_length=50)
    poids_kg=models.DecimalField(max_digits=10,decimal_places=2,validators=[MinValueValidator(Decimal('0.01'),"Un poids nul ne peut pas être accepté")])
    date_souhaitee=models.DateField()
    description=models.TextField(blank=True,null=True)
    statut=models.CharField(max_length=20,choices=STATUT_CHOICES,default='publiee')
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now=True)
    entreprise=models.ForeignKey('EntrepriseApp.Entreprise',on_delete=models.CASCADE,related_name='expeditions')

    def clean(self):
        super().clean()
        if self.entreprise_id and self.entreprise.type_entreprise!='chargeur':
            raise ValidationError({'entreprise':"L'expédition doit être publiée par une entreprise de type 'chargeur'."})

    def save(self,*args,**kwargs):
        if not self.reference:
            self.reference=self._generer_ref()
        self.full_clean()
        return super().save(*args,**kwargs)

    @classmethod
    def _generer_ref(cls):
        annee=timezone.now().strftime('%y')
        prefix=f"EXP-{annee}-"
        last_el=cls.objects.filter(reference__startswith=prefix).order_by('reference').last()
        compteur=int(last_el.reference[-5:])+1 if last_el else 1
        if compteur>99999:
            raise ValidationError("Le compteur a dépassé la limite de 99999.")
        return f"{prefix}{compteur:05d}"

    def __str__(self):
        return self.reference
