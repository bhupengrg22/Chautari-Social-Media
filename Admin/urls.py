from django.urls import path
from Admin import views

urlpatterns = [
    path('panel/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/flagged-posts/', views.view_flagged_posts_for_superadmin, name='flagged_posts_superadmin'),
    path('admin/review-post/<int:moderation_id>/', views.superadmin_review_post, name='superadmin_review_post'),
]
