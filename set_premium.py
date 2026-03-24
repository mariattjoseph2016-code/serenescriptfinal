import os
import django
from django.utils import timezone
from datetime import timedelta

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'serene_script.settings')
django.setup()

from django.contrib.auth.models import User
from diary.models import UserProfile, Template, Font

def set_premium_status(username):
    try:
        # Get the user
        user = User.objects.get(username=username)
        
        # Get or create user profile
        profile, created = UserProfile.objects.get_or_create(user=user)
        
        # Set premium status
        profile.is_premium = True
        profile.premium_expiry = timezone.now() + timedelta(days=365)
        
        # Add all premium templates and fonts
        premium_templates = Template.objects.filter(is_premium=True)
        premium_fonts = Font.objects.filter(is_premium=True)
        
        # Clear existing relationships first
        profile.premium_templates.clear()
        profile.premium_fonts.clear()
        
        # Add premium templates and fonts
        for template in premium_templates:
            profile.premium_templates.add(template)
        
        for font in premium_fonts:
            profile.premium_fonts.add(font)
        
        # Save the profile
        profile.save()
        
        print(f"User '{username}' has been upgraded to premium status.")
        print(f"Added {premium_templates.count()} premium templates and {premium_fonts.count()} premium fonts.")
        
    except User.DoesNotExist:
        print(f"User '{username}' not found.")
        
        # List available users
        print("\nAvailable users:")
        for u in User.objects.all():
            print(f"- {u.username}")

if __name__ == "__main__":
    # Ask for username
    username = input("Enter username to upgrade to premium: ")
    set_premium_status(username) 