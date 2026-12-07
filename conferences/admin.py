from django.contrib import admin
from .models import Category, Conference, Section, Talk, Registration, RegistrationStatusHistory, Notification

@admin.register(Conference)
class ConferenceAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'organizer', 'start_date', 'max_participants', 'status')
    list_filter = ('status', 'category', 'start_date')
    search_fields = ('title', 'description')

@admin.register(Talk)
class TalkAdmin(admin.ModelAdmin):
    list_display = ('title', 'speaker', 'section', 'start_time', 'status')
    list_filter = ('status', 'section__conference')
    search_fields = ('title', 'speaker__username')

@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ('ticket_code', 'user', 'conference', 'status', 'created_at')
    list_filter = ('status', 'conference')
    search_fields = ('ticket_code', 'user__username')

admin.site.register([Category, Section, RegistrationStatusHistory, Notification])
