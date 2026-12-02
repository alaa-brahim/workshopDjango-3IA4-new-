from django.urls import path

from VehiculeApp.views import *

app_name = "Vehicules"
urlpatterns = [
    path("", VehiculeListView.as_view(), name="liste"),
    path("create/", VehiculeCreateView.as_view(), name="create"),
    path("update/<int:pk>/", VehiculeUpdateView.as_view(), name="update"),
    path("delete/<int:pk>/", VehiculeDeleteView.as_view(), name="delete"),
]
