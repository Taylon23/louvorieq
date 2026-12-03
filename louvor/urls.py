from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = "louvor"

urlpatterns = [
    path("", views.escala, name="escala"),
    path("salvar/", views.salvar_dia, name="salvar"),
    path("restaurar/", views.restaurar_padrao, name="restaurar"),
    path(
        "entrar/",
        auth_views.LoginView.as_view(template_name="louvor/login.html"),
        name="login",
    ),
    path("sair/", auth_views.LogoutView.as_view(next_page="louvor:escala"), name="logout"),
]