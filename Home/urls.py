from django.urls import path
from Home import views

urlpatterns = [
    path("", views.Index, name="index"),
    # path("Messenger/", views.messenger, name="messenger"),
    path("Communities/", views.communities, name="communities"),
    path("Events/", views.events, name="events"),
    path('notifications/mobile/', views.mobile_notifications_view, name='mobile_notifications'),
    path('notifications/', views.fetch_notifications, name='fetch_notifications'),
    
]
