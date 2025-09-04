from django.urls import path
from . import views, customer_views

urlpatterns = [
    # Admin URLs (existing)
    path('', views.dashboard, name='dashboard'),
    path('products/', views.product_list, name='product_list'),
    path('products/<int:pk>/', views.product_detail, name='product_detail'),
    path('products/add/', views.add_product, name='add_product'),
    path('customers/', views.customer_list, name='customer_list'),
    path('orders/', views.order_list, name='order_list'),
    path('live-orders/', views.live_orders, name='live_orders'),
    path('orders/<int:order_id>/update-status/', views.update_order_status, name='update_order_status'),
    path('inventory/', views.inventory_report, name='inventory_report'),
    path('ajax/add-category/', views.add_category_ajax, name='add_category_ajax'),
    path('ajax/add-supplier/', views.add_supplier_ajax, name='add_supplier_ajax'),
    
    # Customer URLs (new)
    path('store/', customer_views.customer_store, name='customer_store'),
    path('catalog/', customer_views.product_catalog, name='product_catalog'),
    path('product/<int:pk>/', customer_views.product_detail_customer, name='product_detail_customer'),
    path('cart/', customer_views.view_cart, name='view_cart'),
    path('cart/add/', customer_views.add_to_cart, name='add_to_cart'),
    path('cart/update/', customer_views.update_cart, name='update_cart'),
    path('checkout/', customer_views.checkout, name='checkout'),
    path('order-success/<int:order_id>/', customer_views.order_success, name='order_success'),
    path('register/', customer_views.customer_register, name='customer_register'),
    path('login/', customer_views.customer_login, name='customer_login'),
    path('logout/', customer_views.customer_logout, name='customer_logout'),
    path('profile/', customer_views.customer_profile, name='customer_profile'),
]
