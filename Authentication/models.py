from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager

# Custom User Manager
class CustomUserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email field is required")
        email = self.normalize_email(email)
        extra_fields.setdefault("is_active", True)  # Activate user by default
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(email=email, password=password, **extra_fields)

# Custom User Model
class User(AbstractUser):
    username = None  # Remove username field
    email = models.EmailField(unique=True)  # Email as unique identifier
    phone = models.CharField(max_length=15, blank=True, null=True)
    is_admin = models.BooleanField(default=False)  # Custom admin flag
    is_user = models.BooleanField(default=True)   # Custom user flag
    otp = models.CharField(max_length=6, blank=True, null=True)  # OTP for email verification
    otp_created_at = models.DateTimeField(blank=True, null=True)  # Timestamp for OTP expiration

    USERNAME_FIELD = 'email'  # Use email as login field
    REQUIRED_FIELDS = []  # No additional fields required

    objects = CustomUserManager()  # Attach custom manager

    def __str__(self):
        return self.email

    def is_otp_valid(self):
        """ Check if OTP is still valid (within 2 minutes) """
        if self.otp and self.otp_created_at:
            return now() < self.otp_created_at + timedelta(minutes=2)
        return False
