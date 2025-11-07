from django.db import models
from django.contrib.auth import get_user_model
from Circle.models import Circle

User = get_user_model()

class Post(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posts')
    circle = models.ForeignKey('Circle.Circle', on_delete=models.CASCADE, related_name='posts', blank=True, null=True)
    content = models.TextField()
    is_public = models.BooleanField(default=True)
    media = models.FileField(upload_to='posts/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_approved = models.BooleanField(default=False)

    def __str__(self):
        full_name = getattr(self.user.profile, 'full_name', self.user.email if self.user else "Unknown User")
        return f'Post by {full_name}'

class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        full_name = getattr(self.user.profile, 'full_name', self.user.email if self.user else "Unknown User")
        post_id = self.post.id if self.post else "deleted post"
        return f'Comment by {full_name} on {post_id}'

class Like(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='likes')
    user = models.ForeignKey(User, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('post', 'user')

    def __str__(self):
        full_name = getattr(self.user.profile, 'full_name', self.user.email if self.user else "Unknown User")
        post_id = self.post.id if self.post else "deleted post"
        return f'{full_name} liked {post_id}'

class Notification(models.Model):
    NOTIFICATION_TYPES = (
        ('like', 'Like'),
        ('comment', 'Comment'),
        ('join_request', 'Join Request'),
        ('approval', 'Approval'),
        ('rejection', 'Rejection'),
        ('flagged', 'Flagged'),
        ('warning', 'Warning'),
        ('restriction', 'Restriction'),
        ('ban', 'Ban'),
    )

    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    sender = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='sent_notifications')
    post = models.ForeignKey('Post', on_delete=models.CASCADE, related_name='notifications', null=True, blank=True)
    notification_type = models.CharField(max_length=15, choices=NOTIFICATION_TYPES)
    circle = models.ForeignKey(Circle, on_delete=models.CASCADE, blank=True, null=True)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    target_url = models.URLField(blank=True, null=True)

    def __str__(self):
        sender_name = self.sender.email if self.sender else "System"
        action = self.get_notification_type_display()
        post_id = self.post.id if self.post else "deleted post"
        return f"{sender_name} {action}d on {post_id}"

    @staticmethod
    def limit_notifications(user):
        notifications = Notification.objects.filter(recipient=user).order_by('-created_at')
        if notifications.count() > 30:
            notifications[30:].delete()

class PostMedia(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='media_files')
    file = models.FileField(upload_to='posts/')

    def __str__(self):
        return f"Media for Post {self.post.id if self.post else 'deleted'}"

class ModerationQueue(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    post = models.ForeignKey(Post, on_delete=models.CASCADE)
    image = models.ImageField(upload_to='moderation/', blank=True, null=True)
    text = models.TextField(blank=True)
    reason = models.CharField(max_length=100)
    reviewed_by_admin = models.BooleanField(default=False)
    reviewed_by_superadmin = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Flagged by {self.user.email if self.user else 'Unknown'} – {self.reason}"

class UserReport(models.Model):
    reporter = models.ForeignKey(User, on_delete=models.CASCADE)
    post = models.ForeignKey(Post, on_delete=models.CASCADE)
    reason = models.CharField(max_length=200)
    reviewed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        email = self.reporter.email if self.reporter else "Unknown"
        post_id = self.post.id if self.post else "deleted"
        return f"{email} reported Post {post_id}"

class PostReport(models.Model):
    post = models.ForeignKey('Post', on_delete=models.CASCADE, related_name='reports')
    reported_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reported_posts')
    reason = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('post', 'reported_by')

    def __str__(self):
        post_id = self.post.id if self.post else "deleted"
        username = self.reported_by.username if self.reported_by else "Unknown"
        return f"Report on {post_id} by {username}"
