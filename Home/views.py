from User.models import Profile  # Import the Profile model
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse,HttpResponseForbidden
from Post.models import Post, Comment, Like
from Post.forms import PostForm, CommentForm
from django.utils.timesince import timesince
from django.utils.timezone import now
from django.contrib import messages
from Circle.models import Circle, CircleMembership
import random

# Create your views here.

def landingpage(request):
    
    return render(request, 'Home/landingpage.html')

import pprint


@login_required
def Index(request):
    # ✅ Get all circles the user is a member of
    joined_circles = CircleMembership.objects.filter(user=request.user).select_related('circle')
    joined_circle_ids = joined_circles.values_list('circle_id', flat=True)

    # ✅ Fetch posts only from those circles
    posts = Post.objects.filter(circle_id__in=joined_circle_ids).select_related('user', 'user__profile').prefetch_related('media_files').order_by('-created_at')

    # ✅ Shuffle posts for randomness
    post_list = list(posts)
    random.shuffle(post_list)

    profile_map = {p.user_id: p for p in Profile.objects.filter(user_id__in=[p.user_id for p in post_list])}

    post_details = []
    for post in post_list:
        profile = profile_map.get(post.user_id)
        profile_pic = profile.profile_pic.url if profile and profile.profile_pic else static('img/default_profile.png')
        full_name = profile.full_name if profile else post.user.get_full_name() or post.user.username
        comment_count = post.comments.count()

        post_details.append({
            'post': post,
            'full_name': full_name,
            'profile_pic': profile_pic,
            'like_count': post.likes.count(),
            'liked_users': post.likes.all()[:5],
            'comment_count': comment_count,
            'circle': post.circle
        })

    # Fetch random 4 suggested Circles (excluding already joined ones)
    suggested_circles = Circle.objects.exclude(id__in=joined_circle_ids).order_by('?')[:4]

    context = {
        'user_data': request.user.profile,
        'post_details': post_details,
        'joined_circles': joined_circles,
        'suggested_circles': suggested_circles,
    }

    return render(request, 'home/index.html', context)

@login_required
def communities(request):
    return render(request, 'Home/notification.html')
    
from Post.models import Notification

# @login_required
# def fetch_notifications(request):
#     """
#     Returns JSON data for the logged-in user's notifications.
#     """
#     user = request.user
#     user_notifications = Notification.objects.filter(user=user).order_by('-created_at')
    
#     # Count unread
#     unread_count = user_notifications.filter(is_read=False).count()
    
#     # Build a list of dicts to serialize as JSON
#     notification_list = []
#     for n in user_notifications:
#         notification_list.append({
#             'id': n.id,
#             'message': n.message,
#             'created_at': n.created_at.strftime('%Y-%m-%d %H:%M'),
#             'is_read': n.is_read,
#         })
    
#     data = {
#         'notifications': notification_list,
#         'unread_count': unread_count,
#     }
#     return JsonResponse(data)
#     return render(request, 'Home/notification.html')
    

@login_required
def events(request):
    
    return render(request, 'Home/menu.html')

@login_required
def mobile_notifications_view(request):
    return render(request, 'Post/mobile_notifications.html')

@login_required
def fetch_notifications(request):
    try:
        notifications = Notification.objects.filter(user=request.user).order_by('-created_at')[:20]
        unread_count = notifications.filter(is_read=False).count()

        data = {
            "notifications": [
                {
                    "id": n.id,
                    "message": n.message,
                    "created_at": timesince(n.created_at, now()),
                    "is_read": n.is_read
                }
                for n in notifications
            ],
            "unread_count": unread_count
        }
        return JsonResponse(data)
    
    except Exception as e:
        # Log the error to terminal for debugging
        print("❌ Error in fetch_notifications:", str(e))
        return HttpResponseServerError("Something went wrong: " + str(e))