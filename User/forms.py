from django import forms
from .models import Profile

class ProfileForm(forms.ModelForm):
    full_name = forms.CharField(max_length=255, required=True)
    dob = forms.DateField(required=True, widget=forms.DateInput(attrs={'type': 'date'}))
    gender_choices = [('M', 'Male'), ('F', 'Female'), ('O', 'Other')]
    gender = forms.ChoiceField(choices=gender_choices, required=True)
    profile_pic = forms.ImageField(required=False)

    class Meta:
        model = Profile
        fields = ['full_name', 'dob', 'gender', 'profile_pic']