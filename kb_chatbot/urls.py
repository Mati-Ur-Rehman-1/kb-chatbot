from django.urls import path
from . import views

urlpatterns = [
    path('upload/', views.upload),
    path('url/', views.add_url),
    path('list/', views.list_documents),
    path('delete/<int:document_id>/', views.delete_document),
    path('replace/<int:document_id>/', views.replace_document),
    path('documents/<int:document_id>/status/', views.document_status),
]





