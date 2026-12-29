from django.urls import path
from . import views

urlpatterns = [

    path('register/', views.register, name='register'),

    path('login/', views.login, name='login'),

    path('logout/', views.logout, name='logout'),

    path('my-account/', views.my_account, name='my_account'),

    path('edit-profile/', views.edit_profile, name='edit_profile'),

    path('add-address/', views.add_address, name='add_address'),

    path('edit-address/<int:id>/', views.edit_address, name='edit_address'),

    path('delete-address/<int:id>/', views.delete_address, name='delete_address'),

]