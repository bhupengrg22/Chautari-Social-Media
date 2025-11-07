from django.urls import path
from .views import register, verify_otp, login_view,logout_view

urlpatterns = [
    path('register/', register, name='register'),
    path('verify_otp/<int:user_id>/', verify_otp, name='verify_otp'),
    path('login/', login_view, name='login_view'),
    # path('resend_otp/<int:user_id>/', resend_otp, name='resend_otp'),
    path('logout/',logout_view,name='logout_view'),
    # path('panel')
]