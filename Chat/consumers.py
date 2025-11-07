import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.core.files.base import ContentFile
from django.templatetags.static import static
from .models import ChatRoom, ChatMessage, CallLog
from Authentication.models import User
import base64
import uuid


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_id = self.scope['url_route']['kwargs']['room_id']
        self.room_group_name = f'chat_{self.room_id}'
        self.user = self.scope["user"]

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data):
        data = json.loads(text_data)

        if data.get("message"):
            saved_msg = await self.save_message(data)
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'chat_message',
                    'message': saved_msg.content,
                    'message_id': saved_msg.id,
                    'timestamp': saved_msg.timestamp.isoformat(),
                    'user': await self.get_user_full_name(),
                    'user_id': self.user.id,
                    'room_id': self.room_id,
                    'reply_to': data.get("reply_to"),
                }
            )
            await self.send_notifications()

        elif data.get("typing"):
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'typing',
                    'user': await self.get_user_full_name(),
                    'user_id': self.user.id
                }
            )

        elif data.get("mark_read"):
            unread_messages = await self.get_unread_messages_to_mark()
            for msg in unread_messages:
                await database_sync_to_async(msg.seen_by.add)(self.user)

            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "message.read",
                    "reader_id": self.user.id
                }
            )

        elif data.get("delete_for_everyone"):
            await self.delete_for_everyone(data["msg_id"])

        elif data.get("delete_for_me"):
            await self.delete_for_me(data["msg_id"])

        elif data.get("media_base64"):
            saved_msg = await self.save_media(data)
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'media_message',
                    'media_url': saved_msg.media.url,
                    'message_id': saved_msg.id,
                    'timestamp': saved_msg.timestamp.isoformat(),
                    'user': await self.get_user_full_name(),
                    'user_id': self.user.id,
                    'room_id': self.room_id,
                    'media_type': saved_msg.media.url.split('.')[-1]
                }
            )

    async def chat_message(self, event):
        await self.send(text_data=json.dumps(event))

    async def media_message(self, event):
        await self.send(text_data=json.dumps(event))

    async def typing(self, event):
        await self.send(text_data=json.dumps({
            'typing': True,
            'user': event['user'],
            'user_id': event['user_id']
        }))

    async def message_read(self, event):
        await self.send(text_data=json.dumps({
            "read_by": event["reader_id"]
        }))

    # === Helpers ===
    @database_sync_to_async
    def get_unread_messages_to_mark(self):
        return list(ChatMessage.objects.filter(
            room_id=self.room_id
        ).exclude(sender=self.user).exclude(seen_by=self.user))

    @database_sync_to_async
    def save_message(self, data):
        room = ChatRoom.objects.get(id=self.room_id)
        reply_to_id = data.get("reply_to")
        reply_to_msg = ChatMessage.objects.filter(id=reply_to_id).first() if reply_to_id else None

        return ChatMessage.objects.create(
            room=room,
            sender=self.user,
            content=data["message"],
            reply_to=reply_to_msg
        )

    @database_sync_to_async
    def save_media(self, data):
        room = ChatRoom.objects.get(id=self.room_id)
        format, imgstr = data['media_base64'].split(';base64,')
        ext = format.split('/')[-1]
        file_data = ContentFile(base64.b64decode(imgstr), name=f"{uuid.uuid4()}.{ext}")
        return ChatMessage.objects.create(
            room=room,
            sender=self.user,
            message_type="media",
            media=file_data
        )

    @database_sync_to_async
    def delete_for_everyone(self, msg_id):
        msg = ChatMessage.objects.filter(id=msg_id, sender=self.user).first()
        if msg:
            msg.is_deleted_for_everyone = True
            msg.deleted_by = self.user
            msg.save()

    @database_sync_to_async
    def delete_for_me(self, msg_id):
        msg = ChatMessage.objects.get(id=msg_id)
        msg.seen_by.remove(self.user)

    @database_sync_to_async
    def get_user_full_name(self):
        profile = getattr(self.user, "profile", None)
        return profile.full_name if profile else self.user.email

    @database_sync_to_async
    def get_unread_counts(self):
        room = ChatRoom.objects.get(id=self.room_id)
        unread_data = {}
        for user in room.members.exclude(id=self.user.id):
            unread_count = ChatMessage.objects.filter(
                room=room
            ).exclude(seen_by=user).exclude(sender=user).count()
            unread_data[user.id] = unread_count
        return unread_data

    async def send_notifications(self):
        unread_data = await self.get_unread_counts()
        for user_id, count in unread_data.items():
            await self.channel_layer.group_send(
                f'notif_{user_id}',
                {
                    'type': 'send_unread',
                    'count': count
                }
            )



# === NotificationConsumer: Handles all global call events ===
class NotificationConsumer(AsyncWebsocketConsumer):
    call_states = {}  # Format: {room_id: set(user_ids)}

    async def connect(self):
        self.user = self.scope["user"]
        if not self.user.is_authenticated:
            await self.close()
            return

        self.group_name = f"notif_{self.user.id}"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive(self, text_data):
        data = json.loads(text_data)
        room_id = data.get("room_id")
        if not room_id:
            return

        # ==== Call Initiated ====
        if data.get("incoming_call"):
            caller_name = await self.get_user_full_name()
            room = await database_sync_to_async(ChatRoom.objects.get)(id=room_id)
            members = await database_sync_to_async(lambda: list(room.members.exclude(id=self.user.id)))()

            NotificationConsumer.call_states[room_id] = set([self.user.id])  # Caller joins first

            for member in members:
                await self.channel_layer.group_send(
                    f"notif_{member.id}",
                    {
                        "type": "incoming_call",
                        "room_id": room_id,
                        "caller": caller_name,
                        "caller_id": self.user.id
                    }
                )

        # ==== Answered ====
        elif data.get("call_joined"):
            NotificationConsumer.call_states.setdefault(room_id, set()).add(self.user.id)

            # ✅ Log answered call message
            new_msg = await self.log_call_status_to_chat(room_id, self.user.id, "answered")

            await self.broadcast_to_others(room_id, {
                "type": "call_joined",
                "user_id": self.user.id,
                "user_name": await self.get_user_full_name(),
                "profile_pic": await self.get_user_profile_pic()
            })


        # ==== Declined ====
        elif data.get("call_declined"):
            new_msg = await self.log_call_status_to_chat(room_id, self.user.id, "declined")

            await self.broadcast_to_others(room_id, {
                "type": "call_declined",
                "user_id": self.user.id
            })
            NotificationConsumer.call_states.pop(room_id, None)


        # ==== Leave Call ====
        elif data.get("leave_call"):
            room_id = data["room_id"]
            total_members = await self.get_member_count(room_id)
            has_receiver = room_id in NotificationConsumer.call_states and len(NotificationConsumer.call_states[room_id]) > 1

            if not has_receiver:
                # Caller canceled before anyone answered
                room = await database_sync_to_async(ChatRoom.objects.get)(id=room_id)
                members = await database_sync_to_async(lambda: list(room.members.exclude(id=self.user.id)))()

                # 🔔 Notify other users
                for member in members:
                    await self.channel_layer.group_send(
                        f"notif_{member.id}",
                        {
                            "type": "leave_call",
                            "sender_id": self.user.id,
                            "is_group": total_members > 2,
                            "user_name": await self.get_user_full_name(),
                            "caller_left_early": True,
                            "room_id": room_id
                        }
                    )

                # ✅ Log the missed call as a chat message
                new_msg = await self.log_call_status_to_chat(room_id, self.user.id, "missed")

                await self.channel_layer.group_send(
                    f"chat_{room_id}",
                    {
                        "type": "chat_message",
                        "message": "Missed call",
                        "user_id": self.user.id,
                        "message_id": new_msg.id,
                        "message_type": "call_log",
                        "call_status": "missed",
                        "timestamp": str(new_msg.timestamp),
                    }
                )

                NotificationConsumer.call_states.pop(room_id, None)
                return
            
        # ==== Force Mute ====
        elif data.get("force_mute"):
            await self.broadcast_to_others(room_id, {
                "type": "force_mute",
                "sender_id": self.user.id
            })

    # === Event Handlers ===

    async def incoming_call(self, event):
        await self.send(text_data=json.dumps({
            "incoming_call": True,
            "room_id": event["room_id"],
            "caller": event["caller"]
        }))

    async def call_declined(self, event):
        await self.send(text_data=json.dumps({
            "call_declined": True,
            "user_id": event["user_id"]
        }))

    async def call_joined(self, event):
        if self.user.id != event["user_id"]:
            await self.send(text_data=json.dumps({
                "call_joined": True,
                "user_id": event["user_id"],
                "user_name": event["user_name"],
                "profile_pic": event["profile_pic"]
                
            }))

    async def leave_call(self, event):
        if self.user.id != event["sender_id"]:
            await self.send(text_data=json.dumps({
                "leave_call": True,
                "is_group": event["is_group"],
                "user_name": event["user_name"],
                "caller_left_early": event.get("caller_left_early", False),
                "room_id": event["room_id"] 
            }))

    async def force_mute(self, event):
        if self.user.id != event["sender_id"]:
            await self.send(text_data=json.dumps({
                "force_mute": True
            }))

    # === Helpers ===

    @database_sync_to_async
    def get_member_count(self, room_id):
        return ChatRoom.objects.get(id=room_id).members.count()

    @database_sync_to_async
    def get_user_full_name(self):
        profile = getattr(self.user, "profile", None)
        return profile.full_name if profile else self.user.email
    
    @database_sync_to_async
    def log_missed_call_to_chat(self, room_id, caller_id):
        room = ChatRoom.objects.get(id=room_id)
        caller = User.objects.get(id=caller_id)

        return ChatMessage.objects.create(
            room=room,
            sender=caller,
            message_type="call_log",
            call_status="missed",
            content="Missed call"
        )
    @database_sync_to_async
    def log_call_status_to_chat(self, room_id, sender_id, status):
        room = ChatRoom.objects.get(id=room_id)
        sender = User.objects.get(id=sender_id)

        status_text = {
            "missed": "📞 Missed call",
            "answered": "✅ Call answered",
            "declined": "❌ Call declined"
        }.get(status, "📞 Call update")

        return ChatMessage.objects.create(
            room=room,
            sender=sender,
            message_type="call_log",
            call_status=status,
            content=status_text
        )



    @database_sync_to_async
    def get_user_profile_pic(self):
        profile = getattr(self.user, "profile", None)
        return profile.profile_pic.url if profile and profile.profile_pic else static('img/default_profile.png')

    async def broadcast_to_others(self, room_id, message):
        room = await database_sync_to_async(ChatRoom.objects.get)(id=room_id)
        members = await database_sync_to_async(lambda: list(room.members.exclude(id=self.user.id)))()
        for member in members:
            await self.channel_layer.group_send(f"notif_{member.id}", message)
