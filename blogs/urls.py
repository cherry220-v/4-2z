from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='posts-list'),
    path('tag/<slug:slug>/', views.hashtag_posts, name='hashtag-posts'),
    path('posts/new/', views.post_create, name='post_create'),
    path('posts/<int:post_id>/', views.post_detail, name='post_detail'),
    path('posts/<int:post_id>/edit/', views.post_edit, name='post_edit'),
    path('posts/<int:post_id>/delete/', views.post_delete, name='post_delete'),
    path('posts/<int:post_id>/files/new/', views.post_add_file, name='post_add_file'),
    path('posts/files/<int:file_id>/delete/', views.post_delete_file, name='post_delete_file'),
    path('posts/<int:post_id>/like/', views.post_like, name='post_like'),
]
