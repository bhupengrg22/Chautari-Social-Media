from django.db import models
from Authentication.models import User
from django.utils import timezone
from datetime import timedelta
from django.conf import settings


class Circle(models.Model):
    VISIBILITY_CHOICES = (
        ('public', 'Public - Anyone can join'),
        ('private', 'Private - Approval required'),
    )

    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, max_length=100)
    rules = models.TextField(blank=True, help_text="Community guidelines or rules (optional)",max_length=500)
    cover_image = models.ImageField(upload_to='circles/', blank=True, null=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_circles')
    created_at = models.DateTimeField(auto_now_add=True)
    visibility = models.CharField(max_length=10, choices=VISIBILITY_CHOICES, default='public')  # NEW

    def __str__(self):
        return self.name


class CircleMembership(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    circle = models.ForeignKey(Circle, on_delete=models.CASCADE, related_name='memberships')
    is_admin = models.BooleanField(default=False)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'circle')

    def __str__(self):
        return f"{self.user.email} in {self.circle.name}"


class CircleJoinRequest(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    circle = models.ForeignKey(Circle, on_delete=models.CASCADE, related_name='join_requests')
    message = models.TextField(blank=True, help_text="Optional message to admin")
    is_approved = models.BooleanField(default=False)
    requested_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'circle')  # Prevent multiple requests

    def __str__(self):
        return f"Join Request: {self.user.email} -> {self.circle.name}"

class CircleRestriction(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    circle = models.ForeignKey(Circle, on_delete=models.CASCADE)
    reason = models.CharField(max_length=255)
    restricted_until = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

# Add to admin or banned user checks in views

def is_user_restricted(user, circle):
    restriction = CircleRestriction.objects.filter(user=user, circle=circle, restricted_until__gt=timezone.now()).first()
    return restriction is not None

class CircleBanList(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    circle = models.ForeignKey('Circle', on_delete=models.CASCADE)
    reason = models.TextField(blank=True, null=True)
    banned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'circle')
        verbose_name = 'Banned User'
        verbose_name_plural = 'Banned Users'

    def __str__(self):
        return f"{self.user.email} banned from {self.circle.name}"