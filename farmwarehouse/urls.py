from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path
from warehouse import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('', views.dashboard, name='dashboard'),
    path('inventory/', views.inventory, name='inventory'),
    path('inventory/new/', views.product_create, name='product_create'),
    path('inventory/<int:pk>/edit/', views.product_edit, name='product_edit'),
    path('suppliers/', views.suppliers, name='suppliers'),
    path('suppliers/new/', views.supplier_create, name='supplier_create'),
    path('movements/', views.movements, name='movements'),
    path('movements/new/', views.movement_create, name='movement_create'),
    path('inventory/export/', views.export_inventory, name='export_inventory'),
]
