from django.contrib import admin
from .models import User, Question, Meta
from django.contrib.auth.admin import UserAdmin
from .models import User
from .models import Card

admin.site.register(User, UserAdmin)
admin.site.register(Question)
admin.site.register(Meta)


@admin.register(Card)
class CardAdmin(admin.ModelAdmin):
    list_display = ("text", "type", "coins", "is_active")
    list_filter = ("type", "is_active")
