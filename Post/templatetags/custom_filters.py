from django import template
from Post.models import Like

register = template.Library()

@register.filter
def has_liked(post, user):
    """Returns True if the user has liked the post, otherwise False."""
    return Like.objects.filter(post=post, user=user).exists()
@register.filter
def is_video(url):
    if not url:
        return False  
    return url.lower().endswith(('.mp4', '.mov', '.webm', '.avi', '.mkv'))
