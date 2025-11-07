from django.contrib import admin
from .models import Post, Comment, Like, Notification, ModerationQueue, UserReport, PostReport

@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ('get_full_name', 'content', 'created_at', 'updated_at')

    def get_full_name(self, obj):
        return obj.user.profile.full_name
    get_full_name.short_description = 'Full Name'

@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('get_full_name', 'post', 'content', 'created_at')

    def get_full_name(self, obj):
        return obj.user.profile.full_name
    get_full_name.short_description = 'Full Name'

@admin.register(Like)
class LikeAdmin(admin.ModelAdmin):
    list_display = ('get_full_name', 'post')

    def get_full_name(self, obj):
        return obj.user.profile.full_name
    get_full_name.short_description = 'Full Name'

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('recipient', 'sender', 'post', 'notification_type', 'is_read', 'created_at')
    list_filter = ('is_read', 'notification_type', 'created_at')
    search_fields = ('sender__username', 'post__content')
    ordering = ('-created_at',)

    def get_post_content(self, obj):
        return obj.post.content if obj.post else "No Post"
    get_post_content.short_description = 'Post Content'

@admin.register(ModerationQueue)
class ModerationQueueAdmin(admin.ModelAdmin):
    list_display = ('user', 'reason', 'reviewed_by_admin', 'reviewed_by_superadmin', 'created_at')
    list_filter = ('reviewed_by_admin', 'reviewed_by_superadmin')
    search_fields = ('user__email', 'reason')

@admin.register(UserReport)
class UserReportAdmin(admin.ModelAdmin):
    list_display = ('reporter', 'post', 'reason', 'reviewed', 'created_at')
    list_filter = ('reviewed',)
    search_fields = ('reporter__email', 'reason')
    
@admin.register(PostReport)
class PostReportAdmin(admin.ModelAdmin):
    list_display = ('post', 'reported_by', 'reason', 'created_at')
    list_filter = ('created_at',)
    ordering = ('-created_at',)


