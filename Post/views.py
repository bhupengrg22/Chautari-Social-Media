from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponseForbidden
from .models import Post, Comment, Like, Notification, PostMedia, ModerationQueue, PostReport
from .forms import PostForm, CommentForm
from django.views.decorators.csrf import csrf_exempt
from django.utils.timesince import timesince
from django.utils.timezone import now
import json
from django.utils import timezone
import requests
from django.contrib import messages
from Circle.models import Circle, CircleMembership, CircleRestriction

# 🔑 Replace with your real API keys
SIGHTENGINE_USER = '1230552568'
SIGHTENGINE_SECRET = 'CVvJhLVLCq7b3h9ECtzoN5k3gE8b2RLy'

def is_image_nsfw_sightengine(file):
    response = requests.post(
        "https://api.sightengine.com/1.0/check.json",
        files={'media': file},
        data={
            'models': 'nudity-2.0,wad',
            'api_user': SIGHTENGINE_USER,
            'api_secret': SIGHTENGINE_SECRET
        }
    )
    result = response.json()
    nudity_score = result.get('nudity', {}).get('raw', 0)
    weapon = result.get('weapon', 0)
    alcohol = result.get('alcohol', 0)
    drugs = result.get('drugs', 0)
    return (nudity_score > 0.6 or weapon > 0.6 or alcohol > 0.6 or drugs > 0.6), result

def post_list(request):
    posts = Post.objects.all().order_by('-created_at')
    return render(request, 'post/post_list.html', {'posts': posts})

@login_required
def create_post(request):
    if request.method == 'POST':
        form = PostForm(request.POST)
        circle_id = request.POST.get('circle_id')
        circle = get_object_or_404(Circle, id=circle_id)

        # Restriction Check
        restriction = CircleRestriction.objects.filter(
            user=request.user,
            circle=circle,
            restricted_until__gt=timezone.now()
        ).first()
        if restriction:
            return HttpResponseForbidden("You are restricted from posting in this circle.")

        # Membership Check (also acts as ban check)
        if not CircleMembership.objects.filter(user=request.user, circle=circle).exists():
            return HttpResponseForbidden("You're not a member of this circle.")

        if form.is_valid():
            media_files = request.FILES.getlist('media')
            content = form.cleaned_data['content']

            post = form.save(commit=False)
            post.user = request.user
            post.circle = circle
            is_admin = CircleMembership.objects.filter(user=request.user, circle=circle, is_admin=True).exists()

            post.is_approved = is_admin
            post.save()

            for file in media_files:
                PostMedia.objects.create(post=post, file=file)

            # NSFW Detection
            flagged = False
            for file in media_files:
                is_flagged, _ = is_image_nsfw_sightengine(file)
                if is_flagged:
                    flagged = True
                    break

            if any(word in content.lower() for word in ['gun', 'weapon', 'drugs', 'nude']):
                flagged = True

            if flagged:
                post.is_approved = False
                post.save()

                ModerationQueue.objects.create(
                    user=request.user,
                    post=post,
                    text=content,
                    reason="Flagged NSFW",
                    reviewed_by_admin=False,
                    reviewed_by_superadmin=False
                )

                Notification.objects.create(
                    recipient=request.user,
                    sender=None,
                    post=post,
                    notification_type='flagged',
                    message="Your post has been flagged and is awaiting admin review.",
                    circle=circle
                )

                messages.warning(request, "Your post has been flagged and is awaiting moderation.")
                return redirect('circle_detail', circle_id=circle.id)

            # Final Message
            if is_admin:
                messages.success(request, "Post published successfully.")
            else:
                messages.info(request, "Post sent for admin approval.")

            return redirect('circle_detail', circle_id=circle.id)

    return redirect('index')


@login_required
def toggle_like(request, post_id):
    """Handles liking and unliking posts"""
    post = get_object_or_404(Post, id=post_id)
    like, created = Like.objects.get_or_create(post=post, user=request.user)

    if not created:
        like.delete()
        liked = False
    else:
        liked = True
        # Create a notification for the post owner
        if request.user != post.user:
            Notification.objects.create(
                recipient=post.user,
                sender=request.user,
                post=post,
                notification_type='like',
                message=f"{request.user.profile.full_name} liked your post."
            )

    return JsonResponse({
        'liked': liked,
        'like_count': post.likes.count()
    })

@login_required
def add_comment(request, post_id):
    """Handles adding a comment"""
    post = get_object_or_404(Post, id=post_id)
    
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            content = data.get('content')
        except json.JSONDecodeError:
            return JsonResponse({'status': 'error', 'message': 'Invalid JSON format'})

        if not content:
            return JsonResponse({'status': 'error', 'message': 'Comment content cannot be empty'})

        try:
            comment = Comment.objects.create(user=request.user, post=post, content=content)

            # Create a notification for the post owner
            if request.user != post.user:
                Notification.objects.create(
                    recipient=post.user,
                    sender=request.user,
                    post=post,
                    notification_type='comment',
                    message=f"{request.user.profile.full_name} commented on your post."
                )

            return JsonResponse({
                'status': 'success',
                'user': request.user.profile.full_name,
                'profile_pic': request.user.profile.profile_pic.url,
                'content': comment.content,
                'created_at': comment.created_at.strftime('%Y-%m-%d %H:%M'),
                'comment_count': post.comments.count()
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': f'Error saving comment: {str(e)}'})

    return JsonResponse({'status': 'error', 'message': 'Invalid method'})

@login_required
def get_comments(request, post_id):
    """Fetch all comments for a post dynamically"""
    post = get_object_or_404(Post, id=post_id)
    comments = post.comments.all().order_by('-created_at')
    
    comments_data = [
        {
            'user': comment.user.profile.full_name,
            'profile_pic': comment.user.profile.profile_pic.url,
            'content': comment.content,
            'created_at': comment.created_at.strftime('%b %d, %Y %I:%M %p')
        }
        for comment in comments
    ]

    
    return JsonResponse({'comments': comments_data})

@login_required
def get_notifications(request):
    """Fetch latest 30 notifications (read + unread) for the dropdown"""
    notifications = request.user.notifications.order_by('-created_at')[:30]

    notifications_data = [
        {
            'id': notification.id,
            'message': notification.message,
            "created_at": timesince(notification.created_at),
            'is_read': notification.is_read,
            'post_id': notification.post.id if notification.post else None
        }
        for notification in notifications
    ]

    return JsonResponse({
        'notifications': notifications_data,
        'unread_count': request.user.notifications.filter(is_read=False).count()
    })

@login_required
def mark_notification_as_read(request, notification_id):
    notification = get_object_or_404(Notification, id=notification_id, recipient=request.user)

    # Mark as read
    notification.is_read = True
    notification.save()

    # Post-related notification (like post approved/rejected)
    if notification.post:
        return redirect('view_post', post_id=notification.post.id)

    # Circle-related redirections
    if notification.circle:
        if notification.notification_type == 'join_request':
            return redirect('circle_admin_dashboard', circle_id=notification.circle.id)
        
        elif notification.notification_type in ['approval', 'rejection', 'warning', 'restriction', 'ban']:
            return redirect('user_status_detail', circle_id=notification.circle.id)

    # Fallback
    return redirect('index')

@login_required
def view_post(request, post_id,):
    """Fetches a single post and its details for viewing."""
    post = get_object_or_404(Post, id=post_id)

    context = {
        'post': post,
        'comments': post.comments.all().order_by('-created_at'),
        'like_count': post.likes.count(),
        'comment_count': post.comments.count(),
        'circle': post.circle
    }
    
    return render(request, 'Post/view_post.html', context)


@login_required
def delete_comment(request, comment_id):
    comment = get_object_or_404(Comment, id=comment_id)

    if request.user == comment.user:
        comment.delete()

    return redirect(request.META.get('HTTP_REFERER', 'home'))


@login_required
@csrf_exempt
def edit_post(request, post_id):
    if request.method == 'POST':
        import json
        data = json.loads(request.body)
        try:
            post = Post.objects.get(id=post_id, user=request.user)
            post.content = data.get('content', post.content)
            post.save()
            return JsonResponse({'success': True})
        except Post.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Post not found'})
    return JsonResponse({'success': False})

@login_required
@csrf_exempt
def delete_post(request, post_id):
    if request.method == 'POST':
        try:
            post = Post.objects.get(id=post_id, user=request.user)
            post.delete()
            return JsonResponse({'success': True})
        except Post.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Post not found'})
    return JsonResponse({'success': False})

@login_required
def report_post(request):
    if request.method == 'POST':
        post_id = request.POST.get('post_id')
        reason = request.POST.get('reason')

        try:
            post = Post.objects.get(id=post_id)
            if post.user == request.user:
                return JsonResponse({'success': False, 'error': 'You cannot report your own post.'})

            report, created = PostReport.objects.get_or_create(post=post, reported_by=request.user)
            if not created:
                return JsonResponse({'success': False, 'error': 'You already reported this post.'})

            report.reason = reason
            messages.success(request, "Post Reported successfully.")
            report.save()
            return JsonResponse({'success': True})
        except Post.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Post not found.'})
    return JsonResponse({'success': False, 'error': 'Invalid request.'})
