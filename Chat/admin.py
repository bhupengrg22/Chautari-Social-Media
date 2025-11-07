from django.contrib import admin
from .models import ChatRoom, ChatMessage, CallLog

@admin.register(ChatRoom)
class ChatRoomAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'is_group', 'created_at']
    search_fields = ['name', 'members__username']
    filter_horizontal = ['members']
    list_filter = ['is_group']

@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ['id', 'room', 'sender', 'message_type', 'call_status', 'timestamp']
    search_fields = ['sender__username', 'room__name', 'room__id']
    list_filter = ['message_type', 'call_status', 'timestamp']

@admin.register(CallLog)
class CallLogAdmin(admin.ModelAdmin):
    list_display = ['id', 'room', 'caller', 'receiver', 'was_answered', 'timestamp']
    search_fields = ['caller__username', 'receiver__username', 'room__name']
    list_filter = ['was_answered', 'timestamp']
