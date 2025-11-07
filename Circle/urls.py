from django.urls import path
from . import views

urlpatterns = [
    path('create/', views.create_circle, name='create_circle'),
    path('<int:circle_id>/detail', views.circle_detail, name='circle_detail'),
    path('<int:circle_id>/leave/', views.leave_circle, name='leave_circle'),
    path('explore/', views.explore_circles, name='explore_circles'),
    path('my-circles/', views.my_circles, name='my_circles'),
    path('join/<int:circle_id>/', views.join_circle, name='join_circle'),
    path('admin-dashboard/<int:circle_id>/', views.manage_circle_view, name='circle_admin_dashboard'),
    path('approve-request/<int:request_id>/', views.approve_join_request, name='approve_join_request'),
    path('promote-admin/<int:circle_id>/<int:member_id>/', views.promote_to_admin, name='promote_to_admin'),
    path('join-request/reject/<int:request_id>/', views.reject_join_request, name='reject_join_request'),
    path('circles/<int:circle_id>/remove-admin/<int:user_id>/', views.remove_admin, name='remove_admin'),
    path('delete-circle/<int:circle_id>/', views.delete_circle, name='delete_circle'),
    path('approve-post/<int:post_id>/', views.approve_post, name='approve_post'),
    path('reject-post/<int:post_id>/', views.reject_post, name='reject_post'),
    path('<int:circle_id>/pending-posts/', views.view_all_pending_posts, name='view_all_pending_posts'),
    path('post/<int:post_id>/approve/', views.approve_post, name='approve_post'),
    path('post/<int:post_id>/reject/', views.reject_post, name='reject_post'),
    path('<int:circle_id>/flagged-posts/', views.view_flagged_posts_for_circle_admin, name='flagged_posts_admin'),
    path('<int:post_id>/approve-flagged/', views.approve_flagged_post_by_admin, name='approve_flagged_post_admin'),
    path('<int:circle_id>/flagged-posts/', views.view_flagged_posts_for_circle_admin, name='flagged_posts_admin'),
    path('<int:post_id>/reject-flagged/', views.reject_flagged_post_by_admin, name='reject_flagged_post_admin'),

    # Circle User
    path('warn-user/<int:user_id>/<int:circle_id>/', views.warn_user, name='warn_user'),
    path('restrict-user/<int:user_id>/<int:circle_id>/', views.restrict_user_7_days, name='restrict_user_7_days'),
    path('ban-user/<int:user_id>/<int:circle_id>/', views.ban_user_from_circle, name='ban_user_from_circle'),
    path('user/<int:circle_id>/reported-posts/', views.user_reports_admin_view, name='reported_posts_admin'),
    path('circle/<int:circle_id>/user-status/', views.user_status_detail, name='user_status_detail'),
    
    # User management
    path('circle/<int:circle_id>/pending-members/', views.pending_members_view, name='pending_members'),
    path('circle/<int:circle_id>/manage-members/', views.manage_members_view, name='manage_members'),






]
