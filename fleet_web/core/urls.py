from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('download/', views.download_csv, name='download_csv'),
    path('graph/<str:graph_type>/', views.graph_detail, name='graph_detail'),
    path('search-suggestions/', views.search_suggestions, name='search_suggestions'),
]
