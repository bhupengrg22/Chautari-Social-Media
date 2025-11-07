from django.shortcuts import render, redirect, get_object_or_404
from .models import Circle, CircleMembership, CircleJoinRequest, CircleRestriction, CircleBanList
from .forms import CircleForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Count
from django.core.paginator import Paginator
from Authentication.models import User
from Post.models import Post ,Like, Comment, Notification,ModerationQueue, PostReport, UserReport
from datetime import timedelta
from django.templatetags.static import static
from django.db.models import Exists, OuterRef
from django.http import JsonResponse, HttpResponseForbidden
import random
from django.urls import reverse
from django.utils import timezone
@login_required
def create_circle(request):
    if request.method == 'POST':
        form = CircleForm(request.POST, request.FILES)
        if form.is_valid():
            circle = form.save(commit=False)
            circle.created_by = request.user
            circle.save()
            CircleMembership.objects.create(user=request.user, circle=circle, is_admin=True)
            messages.success(request, 'Circle created successfully!')
            return redirect('circle_detail', circle.id)
    else:
        form = CircleForm()
    return render(request, 'Circle/create_circle.html', {'form': form})

@login_required
def circle_detail(request, circle_id):
    circle = get_object_or_404(Circle, id=circle_id)

    is_member = CircleMembership.objects.filter(user=request.user, circle=circle).exists()
    is_admin = CircleMembership.objects.filter(user=request.user, circle=circle, is_admin=True).exists()

    restriction = CircleRestriction.objects.filter(
        user=request.user,
        circle=circle,
        restricted_until__gt=timezone.now()
    ).first()
    is_restricted = restriction is not None
    restricted_until = restriction.restricted_until if restriction else None

    is_banned = CircleBanList.objects.filter(user=request.user, circle=circle).exists()
    background_url = circle.cover_image.url if circle.cover_image else static('img/banner.png')

    # ----------- Community Posts -----------
    post_details = []
    posts = []
    if not is_restricted and not is_banned and (circle.visibility == 'public' or is_member or is_admin):
        posts = Post.objects.filter(circle=circle, is_approved=True)\
            .select_related('user', 'user__profile')\
            .prefetch_related('media_files')\
            .order_by('-created_at')

        for post in posts:
            profile_pic = post.user.profile.profile_pic.url if post.user.profile.profile_pic else static('img/default_profile.png')
            full_name = post.user.profile.full_name
            likers = Like.objects.filter(post=post).select_related('user', 'user__profile')
            like_count = likers.count()
            comment_count = Comment.objects.filter(post=post).count()

            post_details.append({
                'post': post,
                'full_name': full_name,
                'profile_pic': profile_pic,
                'likers': [like.user for like in likers],
                'like_count': like_count,
                'comment_count': comment_count,
                'media_files': post.media_files.all()
            })

    # ----------- Automatically Flagged (NSFW etc.) -----------
    # ----------- Flagged Posts (Unreviewed only) -----------
    flagged_post_ids = ModerationQueue.objects.filter(
        post=OuterRef('pk'),
        reviewed_by_admin=False  # ✅ Only unreviewed posts
    )

    flagged_posts = Post.objects.filter(circle=circle)\
        .annotate(is_flagged=Exists(flagged_post_ids))\
        .filter(is_flagged=True)\
        .select_related('user', 'user__profile')

    flagged_posts_count = flagged_posts.count() if is_admin else 0

    # ----------- Reported by Users -----------
    reported_posts = PostReport.objects.filter(post__circle=circle)\
    .exclude(
        Q(reported_by=request.user) |
        Q(post__user=request.user)
    )\
    .select_related('post', 'reported_by', 'post__user', 'post__user__profile')


    # ----------- Base Context FIRST -----------
    context = {
        'circle': circle,
        'background_url': background_url,
        'is_member': is_member,
        'is_admin': is_admin,
        'post_details': post_details,
        'user_data': request.user.profile,
        'user': request.user,
        'restricted': circle.visibility == 'private' and not is_member and not is_admin,
        'is_restricted': is_restricted,
        'restricted_until': restricted_until,
        'is_banned': is_banned,
        'flagged_posts': flagged_posts,
        'reported_posts': reported_posts,
    }

    # ----------- Inject Admin Counts If Admin -----------
    if is_admin:
        pending_posts_count = circle.posts.filter(is_approved=False).count()
        reported_posts_count = reported_posts.count()
        flagged_posts_count = flagged_posts.count()
        pending_users_count = CircleJoinRequest.objects.filter(circle=circle, is_approved=False).count()
        total_pending = pending_posts_count + reported_posts_count + flagged_posts_count + pending_users_count


        context.update({
            'pending_posts_count': pending_posts_count,
            'reported_posts_count': reported_posts_count,
            'flagged_posts_count': flagged_posts_count,
            'pending_users_count': pending_users_count,
            'total_pending': total_pending,
        })


    return render(request, 'Circle/circle_detail.html', context)


@login_required
def leave_circle(request, circle_id):
    circle = get_object_or_404(Circle, id=circle_id)

    try:
        membership = CircleMembership.objects.get(user=request.user, circle=circle)
    except CircleMembership.DoesNotExist:
        messages.error(request, "You are not a member of this circle.")
        return redirect('explore_circles')

    # Check if the user is an admin and the only admin
    if membership.is_admin:
        admin_count = CircleMembership.objects.filter(circle=circle, is_admin=True).count()
        if admin_count == 1:
            return JsonResponse({
                'error': 'only_admin',
                'message': 'You are the only admin of this circle. Please promote another admin or delete the circle.'
            })

    # Proceed with leaving
    membership.delete()
    CircleJoinRequest.objects.filter(user=request.user, circle=circle).delete()

    messages.success(request, f"You have left {circle.name}.")
    return JsonResponse({'success': True})


@login_required
def explore_circles(request):
    search_query = request.GET.get('q', '')
    sort_by = request.GET.get('sort', 'newest')

    circles = Circle.objects.all()

    if search_query:
        circles = circles.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )

    if sort_by == 'popular':
        circles = circles.annotate(member_count=Count('memberships')).order_by('-member_count')

    else:  # default sort: newest
        circles = circles.order_by('-created_at')

    joined_circle_ids = CircleMembership.objects.filter(user=request.user).values_list('circle_id', flat=True)

    context = {
        'circles': circles,
        'search_query': search_query,
        'sort_by': sort_by,
        'joined_circle_ids': joined_circle_ids,
    }

    return render(request, 'Circle/explore_circles.html', context)

@login_required
def my_circles(request):
    # Fetch circles the user has joined
    joined_circles = CircleMembership.objects.filter(user=request.user).select_related('circle')

    context = {
        'joined_circles': joined_circles
    }
    return render(request, 'Circle/my_circles.html', context)


# Circle join request
@login_required
def join_circle(request, circle_id):
    circle = get_object_or_404(Circle, id=circle_id)

    if circle.visibility == 'public':
        # Direct join for public circles
        CircleMembership.objects.get_or_create(user=request.user, circle=circle)
        
        # Clean up any old pending join requests
        CircleJoinRequest.objects.filter(user=request.user, circle=circle).delete()

        messages.success(request, f"You have joined {circle.name}!")
    
    else:
        # Handle private circle join request
        join_request, created = CircleJoinRequest.objects.get_or_create(user=request.user, circle=circle)

        if created:
            messages.info(request, f"Join request sent to {circle.name}'s admins!")

            # ✅ Notify all admins of the circle
            admins = CircleMembership.objects.filter(circle=circle, is_admin=True)
            for admin in admins:
                if admin.user != request.user:
                    Notification.objects.create(
                        recipient=admin.user,
                        sender=request.user,
                        notification_type='join_request',
                        message=f"{request.user.profile.full_name} requested to join '{circle.name}'.",
                        circle=circle
                    )

        else:
            messages.warning(request, "You have already requested to join this Circle.")

    return redirect('explore_circles')

# Admin Dashboard to see Join Requests and Members
from Post.models import Post, ModerationQueue, PostMedia, Comment, Like
from Circle.models import Circle, CircleMembership, CircleJoinRequest
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages

@login_required
def manage_circle_view(request, circle_id):
    circle = get_object_or_404(Circle, id=circle_id)

    try:
        membership = CircleMembership.objects.get(circle=circle, user=request.user)
        if not membership.is_admin:
            messages.error(request, "You are not authorized to manage this circle.")
            return redirect('circle_detail', circle.id)
    except CircleMembership.DoesNotExist:
        messages.error(request, "You are not a member of this circle.")
        return redirect('circle_detail', circle.id)

    admin_count = CircleMembership.objects.filter(circle=circle, is_admin=True).count()

    pending_posts = Post.objects.filter(
        circle=circle,
        is_approved=False
    ).exclude(id__in=ModerationQueue.objects.values_list('post_id', flat=True))

    flagged_posts = ModerationQueue.objects.filter(
        post__circle=circle,
        reviewed_by_admin=False
    )

    # 🔐 Only exclude reports that this admin is involved in (not all admins)
    reported_posts = PostReport.objects.filter(
        post__circle=circle
    ).exclude(
        Q(reported_by=request.user) |
        Q(post__user=request.user)
    ).select_related('post', 'reported_by__profile', 'post__user', 'post__user__profile')

    context = {
        'circle': circle,
        'pending_requests': CircleJoinRequest.objects.filter(circle=circle, is_approved=False),
        'members': CircleMembership.objects.filter(circle=circle).select_related('user'),
        'admin_count': admin_count,
        'pending_posts': pending_posts,
        'flagged_posts': flagged_posts,
        'reported_posts': reported_posts,
    }

    return render(request, 'Circle/manage_circle.html', context)


# Approve Join Request
@login_required
def approve_join_request(request, request_id):
    join_request = get_object_or_404(CircleJoinRequest, id=request_id)
    circle = join_request.circle

    # Only admin can approve
    if not CircleMembership.objects.filter(user=request.user, circle=circle, is_admin=True).exists():
        messages.error(request, "You are not authorized.")
        return redirect('explore_circles')

    # Approve the request
    CircleMembership.objects.create(user=join_request.user, circle=circle)
    join_request.is_approved = True
    join_request.save()

    # ✅ Notify the approved user
    Notification.objects.create(
        recipient=join_request.user,
        sender=request.user,
        notification_type='approval',
        message=f"Your join request to '{circle.name}' was approved.",
        circle=circle,
        target_url=reverse('circle_detail', args=[circle.id])
    )


    messages.success(request, f"{join_request.user.profile.full_name} has been added to {circle.name}!")
    return redirect('circle_admin_dashboard', circle_id=circle.id)
@login_required
def reject_join_request(request, request_id):
    join_request = get_object_or_404(CircleJoinRequest, id=request_id)

    # Check if current user is admin of that circle
    try:
        membership = CircleMembership.objects.get(user=request.user, circle=join_request.circle)
        if not membership.is_admin:
            messages.error(request, "You are not authorized to reject requests for this circle.")
            return redirect('circle_detail', join_request.circle.id)
    except CircleMembership.DoesNotExist:
        messages.error(request, "You are not a member of this circle.")
        return redirect('circle_detail', join_request.circle.id)

    # Delete the request
    join_request.delete()
    messages.success(request, "Join request rejected successfully.")
    return redirect('circle_admin_dashboard', circle_id=join_request.circle.id)


# Promote Member to Admin
@login_required
def promote_to_admin(request, circle_id, member_id):
    circle = get_object_or_404(Circle, id=circle_id)

    if not CircleMembership.objects.filter(user=request.user, circle=circle, is_admin=True).exists():
        messages.error(request, "You are not authorized.")
        return redirect('explore_circles')

    # Count current admins
    current_admins = CircleMembership.objects.filter(circle=circle, is_admin=True).count()

    if current_admins >= 3:
        messages.error(request, "Maximum 3 admins allowed per circle.")
        return redirect('circle_admin_dashboard', circle_id=circle.id)

    membership = get_object_or_404(CircleMembership, circle=circle, user_id=member_id)
    membership.is_admin = True
    membership.save()

    messages.success(request, f"{membership.user.get_full_name()} promoted to Admin!")
    return redirect('circle_admin_dashboard', circle_id=circle.id)

@login_required
def remove_admin(request, circle_id, user_id):
    circle = get_object_or_404(Circle, id=circle_id)

    # Only existing admins of the circle can remove others
    try:
        current_admin = CircleMembership.objects.get(user=request.user, circle=circle)
        if not current_admin.is_admin:
            messages.error(request, "You are not authorized to perform this action.")
            return redirect('circle_detail', circle_id)
    except CircleMembership.DoesNotExist:
        messages.error(request, "You are not a member of this circle.")
        return redirect('circle_detail', circle_id)

    # Prevent removing the creator
    if circle.created_by.id == user_id:
        messages.error(request, "You cannot remove the creator as admin.")
        return redirect('manage_members', circle_id=circle_id)

    member = get_object_or_404(CircleMembership, user__id=user_id, circle=circle)
    if member.is_admin:
        member.is_admin = False
        member.save()
        messages.success(request, "Admin privileges removed.")
    else:
        messages.warning(request, "This user is not an admin.")

    return redirect('circle_admin_dashboard', circle_id=circle_id)

@login_required
def delete_circle(request, circle_id):
    circle = get_object_or_404(Circle, id=circle_id)
    if circle.created_by != request.user:
        return HttpResponseForbidden("You are not allowed to delete this circle.")
    circle.delete()
    messages.success(request, "Circle deleted successfully.")
    return redirect('explore_circles')
  
@login_required
def approve_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    circle = post.circle

    if not CircleMembership.objects.filter(user=request.user, circle=circle, is_admin=True).exists():
        return HttpResponseForbidden("You are not authorized to approve posts.")

    post.is_approved = True
    post.save()

    # 🔔 Notify user
    Notification.objects.create(
        recipient=post.user,
        sender=request.user,
        post=post,
        notification_type='approval',
        message=f"Your post in '{circle.name}' was approved by admin.",
        circle=circle,
        target_url=reverse('view_post', args=[post.id])
    )


    messages.success(request, "Post approved.")
    return redirect('circle_admin_dashboard', circle_id=circle.id)


@login_required
def reject_post(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    circle = post.circle

    if not CircleMembership.objects.filter(user=request.user, circle=circle, is_admin=True).exists():
        return HttpResponseForbidden("You are not authorized to reject posts.")

    Notification.objects.create(
        recipient=post.user,
        sender=request.user,
        post=post,
        notification_type='rejection',
        message=f"Your post in '{circle.name}' was rejected by admin.",
        circle=circle,
        target_url=reverse('circle_detail', args=[circle.id])
    )


    post.delete()
    messages.info(request, "Post rejected and deleted.")
    return redirect('circle_admin_dashboard', circle_id=circle.id)

@login_required
def view_all_pending_posts(request, circle_id):
    circle = get_object_or_404(Circle, id=circle_id)

    pending_posts = Post.objects.filter(circle=circle, is_approved=False).select_related('user', 'user__profile').prefetch_related('media_files')

    post_details = []
    for post in pending_posts:
        media_files = post.media_files.all()
        post_details.append({
            'post': post,
            'full_name': post.user.profile.full_name,
            'profile_pic': post.user.profile.profile_pic.url if post.user.profile.profile_pic else None,
            'media_files': media_files,
        })

    return render(request, 'circle/pending_post.html', {
        'post_details': post_details,
        'circle': circle,
    })
    
@login_required
def view_flagged_posts_for_circle_admin(request, circle_id):
    circle = get_object_or_404(Circle, id=circle_id)

    if not CircleMembership.objects.filter(circle=circle, user=request.user, is_admin=True).exists():
        return redirect('index')

    flagged_entries = ModerationQueue.objects.filter(post__circle=circle, reviewed_by_admin=False)\
                                             .select_related('user', 'post__user', 'post__user__profile')\
                                             .prefetch_related('post__media_files')

    flagged_posts = []
    for entry in flagged_entries:
        post = entry.post
        flagged_posts.append({
            'post': post,
            'flagged_by': entry.user,
            'reason': entry.reason,
            'created_at': entry.created_at,
            'text': entry.text or post.content,
            'media_files': post.media_files.all(),
            'like_count': post.likes.count(),
            'comment_count': post.comments.count(),
            'profile_pic': post.user.profile.profile_pic.url if post.user.profile.profile_pic else None,
            'full_name': post.user.profile.full_name,
        })

    return render(request, 'circle/flagged_posts_admin.html', {
        'flagged_posts': flagged_posts,
        'circle': circle,
    })


@login_required
def approve_flagged_post_by_admin(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    try:
        membership = CircleMembership.objects.get(circle=post.circle, user=request.user)
        if not membership.is_admin:
            messages.error(request, "You are not authorized to approve this post.")
            return redirect('circle_detail', post.circle.id)
    except CircleMembership.DoesNotExist:
        messages.error(request, "You are not a member of this circle.")
        return redirect('circle_detail', post.circle.id)

    post.is_approved = True
    post.save()
    ModerationQueue.objects.filter(post=post).update(reviewed_by_admin=True)

    # 🔔 Notify the post owner
    Notification.objects.create(
        recipient=post.user,
        sender=request.user,
        post=post,
        notification_type='approval',
        message=f"Your flagged post in '{post.circle.name}' was approved by admin.",
        circle=post.circle,
        target_url=reverse('view_post', args=[post.id])
    )

    messages.success(request, "Post approved and published. Superadmin will still review it.")
    return redirect('flagged_posts_admin', post.circle.id)

@login_required
def reject_flagged_post_by_admin(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    try:
        membership = CircleMembership.objects.get(circle=post.circle, user=request.user)
        if not membership.is_admin:
            messages.error(request, "You are not authorized to reject this post.")
            return redirect('circle_detail', post.circle.id)
    except CircleMembership.DoesNotExist:
        messages.error(request, "You are not a member of this circle.")
        return redirect('circle_detail', post.circle.id)

    # Mark moderation as reviewed
    flagged_entry = ModerationQueue.objects.filter(post=post).first()
    if flagged_entry:
        flagged_entry.reviewed_by_admin = True
        flagged_entry.save()

    # ❗ Important: Send rejection notification before deleting
    Notification.objects.create(
        recipient=post.user,
        sender=request.user,
        post=post,
        notification_type='rejection',
        message=f"Your flagged post in '{post.circle.name}' was rejected by admin.",
        circle=post.circle,
        target_url=reverse('circle_detail', args=[post.circle.id])
    )

    post.delete()
    messages.info(request, "Post rejected and deleted.")
    return redirect('flagged_posts_admin', post.circle.id)



@login_required
def warn_user(request, user_id, circle_id):
    target_user = get_object_or_404(User, id=user_id)
    circle = get_object_or_404(Circle, id=circle_id)

    Notification.objects.create(
        recipient=target_user,
        sender=request.user,
        notification_type='warning',
        message=f"You have received a warning from the admin in '{circle.name}'.",
        circle=circle,
        target_url=reverse('circle_detail', args=[circle.id]) + "#warnings"
    )

    messages.success(request, "Warning sent.")
    return redirect('circle_admin_dashboard', circle_id)

@login_required
def restrict_user_7_days(request, user_id, circle_id):
    target_user = get_object_or_404(User, id=user_id)
    circle = get_object_or_404(Circle, id=circle_id)

    CircleRestriction.objects.create(
        user=target_user,
        circle=circle,
        reason="Restricted by admin",
        restricted_until=timezone.now() + timedelta(days=7)
    )

    Notification.objects.create(
        recipient=target_user,
        sender=request.user,
        notification_type='restriction',
        message=f"You have been restricted from '{circle.name}' for 7 days.",
        circle=circle,
        target_url=reverse('circle_detail', args=[circle.id])
    )

    messages.success(request, "User restricted for 7 days.")
    return redirect('circle_admin_dashboard', circle_id)

@login_required
def ban_user_from_circle(request, user_id, circle_id):
    target_user = get_object_or_404(User, id=user_id)
    circle = get_object_or_404(Circle, id=circle_id)

    # Remove from membership
    CircleMembership.objects.filter(user=target_user, circle=circle).delete()

    Notification.objects.create(
        recipient=target_user,
        sender=request.user,
        notification_type='ban',
        message=f"You have been banned from the circle '{circle.name}'.",
        circle=circle,
        target_url=reverse('explore_circles')
    )

    messages.success(request, "User has been banned from the circle.")
    return redirect('circle_admin_dashboard', circle_id)

@login_required
def user_reports_admin_view(request, circle_id):
    circle = get_object_or_404(Circle, id=circle_id)

    # Check if user is a circle admin
    try:
        membership = CircleMembership.objects.get(user=request.user, circle=circle)
        if not membership.is_admin:
            messages.error(request, "You are not authorized to view this page.")
            return redirect('circle_detail', circle.id)
    except CircleMembership.DoesNotExist:
        messages.error(request, "You are not a member of this circle.")
        return redirect('circle_detail', circle.id)

    # ✅ Exclude reports made by or against the logged-in admin
    reported_posts = PostReport.objects.filter(
        post__circle=circle
    ).exclude(
        Q(reported_by=request.user) | Q(post__user=request.user)
    ).select_related(
        'post', 'reported_by__profile', 'post__user', 'post__user__profile'
    ).order_by('-created_at')

    context = {
        'circle': circle,
        'reported_posts': reported_posts,
    }

    return render(request, 'Circle/reported_post.html', context)

@login_required
def user_status_detail(request, circle_id):
    circle = get_object_or_404(Circle, id=circle_id)
    user = request.user

    # Only show data related to the given circle
    warnings = Notification.objects.filter(recipient=user, circle=circle, notification_type='warning')
    flagged_posts = ModerationQueue.objects.filter(user=user, post__circle=circle)
    reports_made = UserReport.objects.filter(reporter=user, post__circle=circle)
    reports_received = PostReport.objects.filter(post__user=user, post__circle=circle)

    context = {
        'circle': circle,
        'warnings': warnings,
        'flagged_posts': flagged_posts,
        'reports_made': reports_made,
        'reports_received': reports_received,
    }
    return render(request, 'Circle/user_status_detail.html', context)


@login_required
def pending_members_view(request, circle_id):
    circle = get_object_or_404(Circle, id=circle_id)
    query = request.GET.get('q', '')
    page = request.GET.get('page', 1)

    pending_requests = CircleJoinRequest.objects.filter(circle=circle, is_approved=False)

    if query:
        pending_requests = pending_requests.filter(
            Q(user__profile__full_name__icontains=query) |
            Q(user__email__icontains=query)
        )

    paginator = Paginator(pending_requests, 5)  # Show 5 per page
    page_obj = paginator.get_page(page)

    return render(request, 'Circle/pending_members_list.html', {
        'circle': circle,
        'pending_requests': page_obj,
        'query': query,
    })



@login_required
def manage_members_view(request, circle_id):
    circle = get_object_or_404(Circle, id=circle_id)
    query = request.GET.get('q', '')
    members_queryset = CircleMembership.objects.filter(circle=circle).select_related('user__profile')

    # Apply search
    if query:
        members_queryset = members_queryset.filter(
            Q(user__profile__full_name__icontains=query) |
            Q(user__email__icontains=query)
        )

    # Paginate results
    paginator = Paginator(members_queryset, 10)  # Show 10 members per page
    page_number = request.GET.get('page')
    members = paginator.get_page(page_number)

    admin_count = CircleMembership.objects.filter(circle=circle, is_admin=True).count()

    return render(request, 'Circle/manage_members_list.html', {
        'circle': circle,
        'members': members,
        'admin_count': admin_count,
        'query': query
    })