
from django.db import models
from django.conf import settings

class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    full_name = models.CharField(max_length=255)
    bio = models.TextField(blank=True, null=True, help_text="Tell us about yourself.")
    dob = models.DateField()
    gender_choices = [('M', 'Male'), ('F', 'Female'), ('O', 'Other')]
    gender = models.CharField(max_length=1, choices=gender_choices)
    profile_pic = models.ImageField(upload_to='profile_pics/', blank=True, null=True, default='img/default_profile.png')

    def __str__(self):
        return f"Profile of {self.full_name}"
