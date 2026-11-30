from django.contrib import admin
from apps.authentication.models import Hospital, User, HospitalMembership, PasswordResetToken

@admin.register(Hospital)
class HospitalAdmin(admin.ModelAdmin):
    list_display = ["id", "hospital_code", "name", "created_at"]
    search_fields = ["hospital_code", "name"]

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ["id", "email", "full_name", "is_active", "created_at"]
    search_fields = ["email", "full_name"]

@admin.register(HospitalMembership)
class HospitalMembershipAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "hospital", "role", "status", "created_at"]
    list_filter = ["role", "status"]
    search_fields = ["user__email", "hospital__name"]
