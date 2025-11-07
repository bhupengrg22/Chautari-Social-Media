from django.db import models
from django.conf import settings
from django.utils import timezone
from Authentication.models import User


class ChatRoom(models.Model):
    is_group = models.BooleanField(default=False)
    name = models.CharField(max_length=255, blank=True)
    members = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='chatrooms')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name or f"DM-{self.pk}"


class ChatMessage(models.Model):
    MESSAGE_TYPES = [
        ('text', 'Text'),
        ('media', 'Media'),
        ('call_log', 'Call Log'),
    ]

    CALL_STATUS = [
        ('missed', 'Missed'),
        ('answered', 'Answered'),
        ('declined', 'Declined'),
        ('cancelled', 'Cancelled'),
    ]

    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    content = models.TextField(blank=True)
    message_type = models.CharField(max_length=20, choices=MESSAGE_TYPES, default='text')
    reply_to = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='replies')
    call_status = models.CharField(max_length=20, choices=CALL_STATUS, blank=True, null=True)
    call_duration = models.DurationField(blank=True, null=True)
    media = models.FileField(upload_to='chat_media/', blank=True, null=True)
    is_deleted_for_everyone = models.BooleanField(default=False)
    deleted_by = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='deleted_messages', blank=True)
    timestamp = models.DateTimeField(default=timezone.now)
    seen_by = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='seen_messages', blank=True)

    def is_seen_by_all(self):
        return self.room.members.count() == self.seen_by.count()

    def is_text(self):
        return self.message_type == 'text'

    def is_media(self):
        return self.message_type == 'media'

    def __str__(self):
        if self.message_type == 'text':
            return f"{self.sender.username}: {self.content[:20]}"
        elif self.message_type == 'call_log':
            return f"{self.sender.username}: Call - {self.call_status}"
        elif self.message_type == 'media':
            return f"{self.sender.username}: Media"
        return f"{self.sender.username}: Message"


class CallLog(models.Model):
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE)
    caller = models.ForeignKey(User, on_delete=models.CASCADE, related_name='calls_made')
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name='calls_received')
    timestamp = models.DateTimeField(auto_now_add=True)
    was_answered = models.BooleanField(default=False)