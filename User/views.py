from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from User.forms import ProfileForm
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
from django.contrib.auth import get_user_model
from Post.models import Post, Comment, Like, PostMedia
from .models import Profile  # Assuming there's a profile model related to the user

def profile_setup(request, user_id):
    user = get_user_model().objects.get(id=user_id)

    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES)
        if form.is_valid():
            profile = form.save(commit=False)
            profile.user = user  # Associate the profile with the user
            profile.save()

            messages.success(request, 'Profile information updated successfully!')
            return redirect('index')  # Redirect to login or home page
    else:
        form = ProfileForm()

    return render(request, 'User/profile_setup.html', {'form': form})

@login_required
def view_profile(request, user_id):
    user = get_object_or_404(get_user_model(), id=user_id)
    profile = get_object_or_404(Profile, user=user)
    
    # Get all posts by this user
    posts = Post.objects.filter(user=user).order_by('-created_at')
    
    # Prepare post details similar to home page
    post_details = []
    for post in posts:
        comment_count = post.comments.count()
        
        post_details.append({
            'post': post,
            'full_name': profile.full_name,
            'profile_pic': profile.profile_pic.url if profile.profile_pic else None,
            'like_count': post.likes.count(),
            'comment_count': comment_count
        })
    
    # Get gallery items (posts with media)
    gallery = PostMedia.objects.filter(post__user=profile.user).order_by('-id')

    
    # Get follow stats
    # followers_count = user.followers.count()
    # following_count = user.following.count()
    
    # Check if current user is following this profile
    # is_following = False
    # if request.user.is_authenticated and request.user != user:
    #     is_following = request.user.following.filter(id=user_id).exists()
    
    context = {
        'user': user,
        'profile': profile,
        'post_details': post_details,
        'gallery': gallery,
        'posts_count': posts.count(),
        # 'followers_count': followers_count,
        # 'following_count': following_count,
        # 'is_following': is_following
    }
    
    return render(request, 'User/view_profile.html', context)

@login_required
def update_profile_pic(request):
    if request.method == 'POST' and request.FILES.get('profile_pic'):
        profile = request.user.profile
        profile.profile_pic = request.FILES['profile_pic']
        profile.save()
        return JsonResponse({'status': 'success', 'new_pic_url': profile.profile_pic.url})
    return JsonResponse({'status': 'error'}, status=400)

@csrf_exempt
@login_required
def update_bio(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        new_bio = data.get('bio', '').strip()
        profile = request.user.profile
        profile.bio = new_bio
        profile.save()
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error'}, status=400)
