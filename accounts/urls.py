from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path, reverse_lazy
from .views import register, ProfileView

app_name = "accounts"
urlpatterns = [
    path("register/", register, name="register"),
    path("login/", LoginView.as_view(template_name="accounts/login.html"), name="login"),
    path("logout/", LogoutView.as_view(next_page=reverse_lazy("accounts:login")), name="logout"),
    path("profile/", ProfileView.as_view(), name="perfil"),
]
