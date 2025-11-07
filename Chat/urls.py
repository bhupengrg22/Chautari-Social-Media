from django.urls import path
from . import views

urlpatterns = [
    path('messenger/', views.messenger, name='messenger'),
    path('room/<int:room_id>/', views.room, name='chat_room'),
    path('start/<int:user_id>/', views.start_chat, name='start_chat'),
    path('load_older/', views.load_older_messages, name='load_older_messages'),
    path('create_group/', views.create_group_chat, name='create_group_chat'),
    path('get_voice_token/', views.get_voice_token, name='get_voice_token'),
    path('call/<int:room_id>/', views.voice_call_page, name='voice_call_page'),
    path("upload_media/", views.upload_media, name="upload_media"),
    path('log_missed_call/', views.log_missed_call, name='log_missed_call'),


]
