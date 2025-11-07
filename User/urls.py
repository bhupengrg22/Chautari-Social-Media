# user/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('profile-setup/<int:user_id>/', views.profile_setup, name='profile_setup'),
    path('user_profile/<int:user_id>/', views.view_profile, name='view_profile'),
    path('profile/update-pic/', views.update_profile_pic, name='update_profile_pic'),
path('profile/update-bio/', views.update_bio, name='update_bio'),

]
