
from django.urls import path
from . import views


urlpatterns = [
    path('dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('', views.product, name='product'),

    # PRODUCT

    # PROFESSIONAL ADMIN DASHBOARD


    path(
        'product-detail/<int:id>/',
        views.product_detail,
        name='product_detail'
    ),

    # CONTACT AND ABOUT
    path('contact/', views.contact, name='contact'),
    path('about/', views.about, name='about'),

    # CART
    path(
        'add-to-cart/<int:id>/',
        views.add_to_cart,
        name='add_to_cart'
    ),

    path('cart/', views.cart, name='cart'),

    path(
        'update-cart/<int:id>/<str:action>/',
        views.update_cart,
        name='update_cart'
    ),

    # COUPONS
    path(
        'apply-coupon/',
        views.apply_coupon,
        name='apply_coupon'
    ),

    path(
        'remove-coupon/',
        views.remove_coupon,
        name='remove_coupon'
    ),

    # CHECKOUT
    path('checkout/', views.checkout, name='checkout'),

    # ORDERS
    path(
        'my-orders/',
        views.my_orders,
        name='my_orders'
    ),

    path(
        'order-detail/<int:order_id>/',
        views.order_detail,
        name='order_detail'
    ),

    # NORMAL LOGIN-BASED TRACKING
    path(
        'track-order/<int:order_id>/',
        views.track_order,
        name='track_order'
    ),

    # SECURE EMAIL TRACKING
    path(
        'track-order/<int:order_id>/<str:token>/',
        views.email_track_order,
        name='email_track_order'
    ),

    path(
        'cancel-order/<int:order_id>/',
        views.cancel_order,
        name='cancel_order'
    ),

    path(
        'order-success/<int:order_id>/',
        views.order_success,
        name='order_success'
    ),

    # DOWNLOAD INVOICE
    path(
        'download-invoice/<int:order_id>/',
        views.download_invoice,
        name='download_invoice'
    ),

    # DEMO PAYMENT
    path(
        'demo-payment/<int:order_id>/',
        views.demo_payment,
        name='demo_payment'
    ),

    # WISHLIST
    path(
        'wishlist/',
        views.wishlist,
        name='wishlist'
    ),

    path(
        'wishlist/toggle/<int:id>/',
        views.toggle_wishlist,
        name='toggle_wishlist'
    ),

    # REVIEWS
    path(
        'review/<int:id>/',
        views.add_review,
        name='add_review'
    ),

    # RETURN REQUEST
    path(
        'return-order/<int:order_id>/',
        views.create_return_request,
        name='create_return_request'
    ),

]
