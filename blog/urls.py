"""
URL configuration for blog project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.views.static import serve as media_serve

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('blogs.urls')),
    path('users/', include('users.urls')),
    # Медиа-файлы (аватары, вложения) раздаём Django — на учебном
    # сервере проект работает в одном контейнере без nginx.
    path('media/<path:path>', media_serve, {'document_root': settings.MEDIA_ROOT}),
]
