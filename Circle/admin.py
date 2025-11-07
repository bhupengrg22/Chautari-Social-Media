from django.contrib import admin
from .models import Circle, CircleMembership, CircleJoinRequest, CircleRestriction, CircleBanList

@admin.register(Circle)
class CircleAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_by', 'visibility', 'created_at')
    search_fields = ('name', 'description', 'created_by__email')
    list_filter = ('visibility', 'created_at')
    readonly_fields = ('created_at',)

@admin.register(CircleMembership)
class CircleMembershipAdmin(admin.ModelAdmin):
    list_display = ('user', 'circle', 'is_admin', 'joined_at')
    search_fields = ('user__email', 'circle__name')
    list_filter = ('is_admin', 'joined_at')
    readonly_fields = ('joined_at',)

@admin.register(CircleJoinRequest)
class CircleJoinRequestAdmin(admin.ModelAdmin):
    list_display = ('user', 'circle', 'is_approved', 'requested_at')
    search_fields = ('user__email', 'circle__name')
    list_filter = ('is_approved', 'requested_at')
    readonly_fields = ('requested_at',)
    
@admin.register(CircleRestriction)
class CircleRestrictionAdmin(admin.ModelAdmin):
    list_display = ('user', 'circle', 'reason', 'restricted_until', 'created_at')
    list_filter = ('reason', 'restricted_until', 'created_at')
    search_fields = ('user__email', 'user__username', 'circle__name')
@admin.register(CircleBanList)
class CircleBanListAdmin(admin.ModelAdmin):
    list_display = ('user', 'circle', 'banned_at')
    search_fields = ('user__email', 'circle__name')