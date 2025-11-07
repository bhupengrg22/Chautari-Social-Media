# post/urls.py
from django.urls import path
from . import views

urlpatterns = [
    # path('', views.post_list, name='post_list'),
    path('create/', views.create_post, name='create_post'),
    # path('<int:post_id>/', views.post_detail, name='post_detail'),
    path('toggle-like/<int:post_id>/', views.toggle_like, name='toggle_like'),
    path('add-comment/<int:post_id>/', views.add_comment, name='add_comment'),
    path('notifications/', views.get_notifications, name='get_notifications'),
    # path('notifications/read/<int:notification_id>/', views.mark_notification_as_read, name='mark_notification_as_read'),
    path('post/<int:post_id>/', views.view_post, name='view_post'),
    path('comment/delete/<int:comment_id>/', views.delete_comment, name='delete_comment'),
    path('<int:post_id>/edit/', views.edit_post, name='edit_post'),
    path('posts/<int:post_id>/delete/', views.delete_post, name='delete_post'),
    path('report-post/', views.report_post, name='report_post'),



]