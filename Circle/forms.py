from django import forms
from .models import Circle

class CircleForm(forms.ModelForm):
    class Meta:
        model = Circle
        fields = ['name', 'description','rules', 'cover_image','visibility']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'rules': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'visibility': forms.Select(attrs={'class': 'form-control'}),
           
        }
