from django.urls import path
from . import views

urlpatterns = [
    path('', views.ImagesView.as_view()),
    path('<str:image_id>/', views.ImageDetailView.as_view()),
]
