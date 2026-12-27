from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('buscar/', views.search_questions, name='search'),
    path('questao/<slug:slug>/', views.question_detail, name='question_detail'),
    path('api/check-answer/<int:questao_id>/', views.check_answer, name='check_answer'),

    path('admin-panel/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-panel/upload/docling/', views.admin_upload_docling, name='admin_upload_docling'),
    path('admin-panel/upload/pymupdf/', views.admin_upload_pymupdf, name='admin_upload_pymupdf'),
    path('admin-panel/upload/docling-pymupdf/', views.admin_upload_docling_pymupdf, name='admin_upload_docling_pymupdf'),
    path('admin-panel/review/<int:exame_id>/', views.admin_review_questions, name='admin_review_questions'),
    path('admin-panel/reset/<int:exame_id>/', views.admin_reset_exame, name='admin_reset_exame'),
]
