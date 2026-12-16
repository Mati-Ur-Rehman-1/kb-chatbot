from django.db import models
from django.contrib.auth.models import AbstractBaseUser
from django.contrib.auth.hashers import make_password, check_password

class Companies(AbstractBaseUser):
    company_name = models.CharField(max_length=255, null= False)
    email = models.EmailField(null = False, unique=True)
    is_approved = models.BooleanField(default=False)
    api_key = models.TextField(null= True)
    allowed_domain = models.TextField(null= True)
    color = models.CharField(max_length=7, default="#9E9999")
    reset_token = models.TextField(null= True)
    reset_token_expires = models.DateTimeField(null= True)
    created_at = models.DateTimeField(auto_now_add= True)
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []



