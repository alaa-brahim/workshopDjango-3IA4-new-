from django.db import models
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
class Vehicule(models.Model):
    TYPE_CHOICES=[
        ('camionnette','Camionnette / utilitaire léger'),
        ('fourgon','Fourgon'),
        ('camion_porteur','Camion porteur'),
        ('semi_remorque','Semi-remorque'),
    ]
    CAPACITE_MAX_KG={
        'camionnette':1500,
        'fourgon':3500,
        'camion_porteur':19000,
        'semi_remorque':26000,
    }
    immatriculation=models.CharField(max_length=20,unique=True)
    type_vehicule=models.CharField(max_length=20,choices=TYPE_CHOICES)
    capacite_kg=models.PositiveIntegerField(validators=[MinValueValidator(1,"Une capacité nulle ne peut pas être acceptée")])
    disponible=models.BooleanField(default=True)
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now=True)
    entreprise=models.ForeignKey('EntrepriseApp.Entreprise',on_delete=models.CASCADE,related_name='vehicules')

    def clean(self):
        super().clean()
        if self.entreprise_id and self.entreprise.type_entreprise!='transporteur':
            raise ValidationError({'entreprise':"Le véhicule doit appartenir à une entreprise de type 'transporteur'."})

    def save(self,*args,**kwargs):
        self.full_clean()
        super().save(*args,**kwargs)

    def __str__(self):
        return f"{self.immatriculation} ({self.get_type_vehicule_display()})"
