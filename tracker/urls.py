from django.urls import path
from . import views

urlpatterns = [
    path("", views.bmi_entry, name="bmi_entry"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("reset/", views.reset_plan, name="reset_plan"),
]
