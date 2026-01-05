from django.contrib import admin
from django.contrib.auth.base_user import AbstractBaseUser
from django.db import models
from django.contrib.auth.models import User, PermissionsMixin
from rest_framework_simplejwt.tokens import RefreshToken

def upload_path_handler(instance, filename):
    return "avatars/{id}/{file}".format(id=instance.user.id, file=filename)

class UserProfile(models.Model):
    created_by = models.OneToOneField(User, on_delete=models.CASCADE, related_name='created_by')
    image = models.ImageField(upload_to=upload_path_handler, blank=True, default='avatars/default.jpeg')
    affiliation = models.CharField(max_length=255, null=False, blank=True)
    provider = models.CharField(max_length=50, null=False, blank=True)

    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def tokens(self, user):
        refresh = RefreshToken.for_user(user)
        return {
            # 'refresh': str(refresh),
            'token': str(refresh.access_token)
        }