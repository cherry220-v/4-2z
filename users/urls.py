from django.contrib.auth.views import LogoutView as BaseLogoutView
from django.urls import path

from . import views

urlpatterns = [
    path("login/", views.LoginView.as_view(), name="login"),
    path("register/", views.RegisterView.as_view(), name="register"),
    path("profile/", views.ProfileView.as_view(), name="profile"),
    # Встроенное представление выхода Django 5.2: сеанс завершается
    # только POST-формой с CSRF-токеном, GET возвращает 405.
    path("logout/", BaseLogoutView.as_view(), name="logout"),
]
