from django.contrib import admin

# Register your models here.
from django.contrib.auth.models import Group
from rest_framework_simplejwt.token_blacklist.admin import OutstandingTokenAdmin
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

from authentication.models import *


class OutstandingTokenAdmin(OutstandingTokenAdmin):
    def has_delete_permission(self, *args, **kwargs):
        return True # or whatever logic you want

class Profile(admin.TabularInline):
    fk_name = "created_by"
    model = UserProfile
    extra = 0
    list_display = ('id', 'created_by','affiliation' 'image')

from django.contrib.auth.admin import UserAdmin
class Useradmin(UserAdmin):
    inlines = [Profile]
    # fields = ('username', 'first_name','last_name', 'email','is_active','is_staff','user_permissions','groups')
    list_display = ('id','username',  'first_name', 'email','is_active','is_staff','last_login',)


admin.site.unregister(User)
admin.site.register(User, Useradmin)
admin.site.unregister(OutstandingToken)
admin.site.register(OutstandingToken, OutstandingTokenAdmin)