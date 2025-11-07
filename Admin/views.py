from django.shortcuts import render

# Create your views here.
def admin_dashboard(request):
    
    return render(request,'Admin/admin_dashboard.html')


def view_flagged_posts_for_superadmin(request):
    if not request.user.is_superuser:
        return redirect('index')

    flagged_posts = ModerationQueue.objects.filter(reviewed_by_superadmin=False)

    return render(request, 'Admin/flagged_posts.html', {'flagged_posts': flagged_posts})

def superadmin_review_post(request, moderation_id):
    if not request.user.is_superuser:
        return redirect('index')

    entry = get_object_or_404(ModerationQueue, id=moderation_id)

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'approve':
            entry.reviewed_by_superadmin = True
            entry.save()
            messages.success(request, "Post reviewed and accepted.")
        elif action == 'delete':
            entry.post.delete()
            entry.delete()
            messages.success(request, "Post deleted permanently.")
        
        return redirect('view_flagged_posts_for_superadmin')

    return render(request, 'Admin/review_post.html', {'entry': entry})
