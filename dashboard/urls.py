from django.urls import path

from . import views

urlpatterns = [
    path('', views.dashboard_home, name='dashboard_home'),
    path('pending/', views.pending_products_view, name='dashboard_pending'),
    path(
        'pending/<int:pk>/approve/',
        views.approve_product_view,
        name='dashboard_product_approve',
    ),
    path(
        'pending/<int:pk>/reject/',
        views.reject_product_view,
        name='dashboard_product_reject',
    ),
]
