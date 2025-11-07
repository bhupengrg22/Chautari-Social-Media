from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.template.loader import render_to_string
from django.db.models import Max
from .models import ChatRoom
from Chat.models import ChatMessage
from Authentication.models import User
from agora_token_builder import RtcTokenBuilder
import time, random
from django.views.decorators.csrf import csrf_exempt
from django.core.files.storage import default_storage

# Messenger main view

@login_required
def messenger(request):
    rooms = request.user.chatrooms.annotate(
        last_msg_time=Max('messages__timestamp')
    ).order_by('-last_msg_time')

    display_rooms = []

    for room in rooms:
        last_msg = room.messages.order_by('-timestamp').first()
        unread_count = room.messages.exclude(seen_by=request.user).exclude(sender=request.user).count()

        if room.is_group:
            display_rooms.append({
                "room": room,
                "display_name": room.name,
                "profile_pic": None,
                "last_message": last_msg,
                "unread_count": unread_count,
            })
        else:
            other_user = room.members.exclude(id=request.user.id).first()
            full_name = other_user.profile.full_name if hasattr(other_user, 'profile') else "Unknown"
            profile_pic = (
                other_user.profile.profile_pic.url
                if hasattr(other_user, 'profile') and other_user.profile.profile_pic
                else None
            )
            display_rooms.append({
                "room": room,
                "display_name": full_name,
                "profile_pic": profile_pic,
                "last_message": last_msg,
                "unread_count": unread_count,
            })

    all_users = User.objects.filter(is_user=True).exclude(id=request.user.id)

    return render(request, 'Chat/messenger.html', {
        'rooms': display_rooms,
        'all_users': all_users,
    })


# Individual chat room view (partial)
@login_required
def room(request, room_id):
    room = get_object_or_404(ChatRoom, id=room_id)
    latest_messages = room.messages.order_by('-timestamp')[:10]
    messages = list(reversed(latest_messages))  # So oldest is on top



    for msg in messages:
        if msg.sender != request.user and request.user not in msg.seen_by.all():
            msg.seen_by.add(request.user)
        msg.seen_by_others = msg.seen_by.exclude(id=request.user.id)


    other_user = None
    group_name = None

    if room.is_group:
        group_name = room.name
    else:
        other_user = room.members.exclude(id=request.user.id).first()

    return render(request, 'Chat/room_partial.html', {
        'room': room,
        'messages': messages,
        'other_user': other_user,
        'group_name': group_name,
    })


# Group chat creation
@login_required
def create_group_chat(request):
    if request.method == "POST":
        name = request.POST.get('name')
        user_ids = request.POST.getlist('users')
        room = ChatRoom.objects.create(is_group=True, name=name)
        room.members.add(request.user)
        room.members.add(*User.objects.filter(id__in=user_ids))
        return redirect('messenger')
    return redirect('messenger')


# One-to-one chat start
@login_required
def start_chat(request, user_id):
    if request.user.id == user_id:
        return redirect('messenger')

    room = ChatRoom.objects.filter(
        is_group=False,
        members__id=request.user.id
    ).filter(
        members__id=user_id
    ).first()

    if not room:
        room = ChatRoom.objects.create(is_group=False)
        room.members.add(request.user.id, user_id)

    return redirect(f'/chat/messenger/?room_id={room.id}')


# AJAX - Load older messages for infinite scroll
@login_required
def load_older_messages(request):
    room_id = request.GET.get("room_id")
    before_id = request.GET.get("before_id")

    try:
        room = ChatRoom.objects.get(id=room_id)
        before_msg = ChatMessage.objects.get(id=before_id)

        messages = ChatMessage.objects.filter(
            room=room,
            timestamp__lt=before_msg.timestamp
        ).order_by('-timestamp')[:10]

        if not messages.exists():
            return JsonResponse({'html': ''})

        messages = sorted(messages, key=lambda x: x.timestamp)

        html = render_to_string("Chat/message_chunk.html", {
            "messages": messages,
            "request": request
        })
        return JsonResponse({"html": html})

    except (ChatRoom.DoesNotExist, ChatMessage.DoesNotExist) as e:
        print(f"Error loading older messages: {str(e)}")
        return JsonResponse({'html': ''}, status=404)

def get_voice_token(request):
    from .models import ChatRoom

    room_id = request.GET.get("room_id")
    user_id = request.user.id

    try:
        room = ChatRoom.objects.get(id=room_id)
    except ChatRoom.DoesNotExist:
        return JsonResponse({"error": "Invalid room"}, status=404)

    is_group = room.is_group
    channel_name = f"group_{room_id}" if is_group else f"private_{room_id}"

    app_id = "d87f471ca375485b939133902f8fab8e"
    app_certificate = "90086cfaf0764a18b27947938b07884e"
    uid = user_id
    role = 1  # host
    expire_time = 3600
    current_time = int(time.time())
    privilege_expire = current_time + expire_time

    token = RtcTokenBuilder.buildTokenWithUid(
        app_id, app_certificate, channel_name, uid, role, privilege_expire
    )

    return JsonResponse({
        "token": token,
        "app_id": app_id,
        "channel": channel_name,
        "uid": uid
    })
    
    
@login_required
def voice_call_page(request, room_id):
    room = get_object_or_404(ChatRoom, id=room_id)
    user = request.user

    other_members = room.members.exclude(id=user.id)
    remote_user = other_members.first() if room.members.count() == 2 else None

    is_caller = request.GET.get('caller') == '1'

    return render(request, 'chat/call.html', {
        'room_id': room.id,
        'user_id': user.id,
        'user_name': user.profile.full_name,
        'profile_pic': user.profile.profile_pic.url if user.profile.profile_pic else None,
        'is_caller': is_caller,  
        'is_group': room.is_group,
        'remote_user_name': remote_user.profile.full_name if remote_user else None,
        'remote_user_pic': remote_user.profile.profile_pic.url if remote_user and remote_user.profile.profile_pic else None,
    })


@csrf_exempt
@login_required
def upload_media(request):
    if request.method == "POST" and request.FILES.get("media"):
        media_file = request.FILES["media"]
        room_id = request.POST.get("room_id")

        room = ChatRoom.objects.get(id=room_id)

        msg = ChatMessage.objects.create(
            room=room,
            sender=request.user,
            message_type="media",
            media=media_file
        )

        # Broadcast via WebSocket (optional)
        from asgiref.sync import async_to_sync
        from channels.layers import get_channel_layer
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)(
            f"chat_{room.id}",
            {
                "type": "chat_message",
                "message": "",  # Blank for media
                "message_id": msg.id,
                "timestamp": msg.timestamp.isoformat(),
                "user": request.user.profile.full_name,
                "user_id": request.user.id,
                "room_id": room.id,
                "media_url": msg.media.url,
                "media_type": "video" if msg.media.url.lower().endswith(".mp4") else "image"
            }
        )

        return JsonResponse({
            "success": True,
            "media_url": msg.media.url,
            "media_type": "video" if msg.media.url.lower().endswith(".mp4") else "image",
            "timestamp": msg.timestamp.isoformat(),
            "user_id": request.user.id,
            "room_id": room.id
        })


    return JsonResponse({"error": "Invalid request"}, status=400)

@csrf_exempt
@login_required
def log_missed_call(request):
    if request.method == "POST":
        data = json.loads(request.body)

        try:
            room = ChatRoom.objects.get(id=data["room_id"])
            caller = User.objects.get(id=data["caller_id"])
            # Optional: get receiver if needed

            msg = ChatMessage.objects.create(
                room=room,
                sender=caller,
                message_type="call_log",
                call_status="missed",
                timestamp=timezone.now()
            )
            return JsonResponse({"success": True, "message_id": msg.id})
        except Exception as e:
            return JsonResponse({"success": False, "error": str(e)})