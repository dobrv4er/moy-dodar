"""
URL configuration for moidodyr project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from django.conf import settings
from product_manager import views
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.index, name='home'),
    path('cleaning/offices/', views.cleaning_offices, name='cleaning_offices'),
    # NEW:
    path('products/search/', views.products_search, name='products_search'),
    path('cleaning/general-pricing/', views.cleaning_general_pricing, name='cleaning_general_pricing'),
    path('products/', views.products_list, name='products'),
    path('products/', views.products_list, name='products'),
    path('product/<slug:slug>/', views.product_detail, name='product_detail'),
    path('products/<slug:slug>/', views.products_by_category, name='products_by_category'),
    path('contacts/', views.contacts, name='contacts'),
    path('cart/', views.cart_detail, name='cart_detail'),
    path('cart/add/<int:product_id>/', views.cart_add, name='cart_add'),
    path('cart/set/<int:product_id>/', views.cart_set_qty, name='cart_set_qty'),
    path('cart/remove/<int:product_id>/', views.cart_remove, name='cart_remove'),
    path('cart/clear/', views.cart_clear, name='cart_clear'),
    
] + static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)\
  + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
