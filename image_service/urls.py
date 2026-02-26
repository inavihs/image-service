from django.urls import path, include
from images.views import index

urlpatterns = [
    path('', index, name='index'),
    path('api/images/', include('images.urls')),
]
