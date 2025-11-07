# utils.py
def get_unread_count(user):
    unread = 0
    for room in user.chatrooms.all():
        for msg in room.messages.exclude(sender=user):
            if user not in msg.seen_by.all():
                unread += 1
    return unread
