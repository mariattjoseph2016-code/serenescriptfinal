import logging
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import DiaryEntry, AccessRequest, UserProfile, Template, Font, Reminder

logger = logging.getLogger(__name__)

class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
        return user

class DiaryEntryForm(forms.ModelForm):
    class Meta:
        model = DiaryEntry
        fields = ['title', 'content', 'is_public', 'template', 'font']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 10}),
            'template': forms.Select(attrs={'class': 'form-control'}),
            'font': forms.Select(attrs={'class': 'form-control'}),
            'is_public': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Check if user is premium
        is_premium = self.user and hasattr(self.user, 'userprofile') and self.user.userprofile.is_premium
        logger.info(f"DiaryEntryForm - User {self.user.username if self.user else 'None'} premium status: {is_premium}")
        
        # Start with default choices
        template_choices = [('default', 'Default Template')]
        font_choices = [('default', 'Default Font')]
        
        # Add templates and fonts from the database
        db_templates = Template.objects.all()
        db_fonts = Font.objects.all()
        
        # Add templates
        for template in db_templates:
            if template.name != 'default':  # Skip default as it's already added
                label = f"{template.name} -(Upgrade to Premium Plan)" if template.is_premium and not is_premium else template.name
                template_choices.append((template.name, label))
        
        # Add fonts
        for font in db_fonts:
            if font.name != 'default':  # Skip default as it's already added
                label = f"{font.name} -(Upgrade to Premium Plan)" if font.is_premium and not is_premium else font.name
                font_choices.append((font.name, label))
        
        # Set the choices for the form fields
        self.fields['template'].choices = template_choices
        self.fields['font'].choices = font_choices
        
        # Log the available choices for debugging
        logger.info(f"DiaryEntryForm - Available templates: {template_choices}")
        logger.info(f"DiaryEntryForm - Available fonts: {font_choices}")

class AccessRequestForm(forms.ModelForm):
    class Meta:
        model = AccessRequest
        fields = ['message']
        widgets = {
            'message': forms.Textarea(attrs={'rows': 4}),
        }

class ShareEntryForm(forms.Form):
    username = forms.CharField(max_length=150)
    expires_at = forms.DateTimeField(required=False, widget=forms.DateTimeInput(attrs={'type': 'datetime-local'}))


class EditProfileForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150, required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    last_name  = forms.CharField(max_length=150, required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    email      = forms.EmailField(required=True, widget=forms.EmailInput(attrs={'class': 'form-control'}))

    # Optional password change fields
    new_password = forms.CharField(
        required=False, label='New Password',
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'autocomplete': 'new-password'}),
        help_text='Leave blank to keep your current password.'
    )
    confirm_password = forms.CharField(
        required=False, label='Confirm New Password',
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'autocomplete': 'new-password'})
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']

    def clean(self):
        cleaned_data = super().clean()
        pw  = cleaned_data.get('new_password')
        pw2 = cleaned_data.get('confirm_password')
        if pw and pw != pw2:
            raise forms.ValidationError("Passwords do not match.")
        return cleaned_data


class ReminderForm(forms.ModelForm):
    class Meta:
        model = Reminder
        fields = ['title', 'note', 'due_date', 'priority']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Reminder title...'}),
            'note': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Add a note (optional)...'}),
            'due_date': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
        }


class PasswordResetRequestForm(forms.Form):
    username = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter your username'}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Enter your registered email'}))

class OTPVerifyForm(forms.Form):
    otp = forms.CharField(max_length=6, min_length=6, widget=forms.TextInput(attrs={'class': 'form-control text-center fs-2 fw-bold', 'placeholder': '000000', 'style': 'letter-spacing: 0.5em;'}))

class SetNewPasswordForm(forms.Form):
    new_password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Enter new password'}))
    confirm_password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm new password'}))

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get('new_password') != cleaned_data.get('confirm_password'):
            raise forms.ValidationError("Passwords do not match.")
        return cleaned_data