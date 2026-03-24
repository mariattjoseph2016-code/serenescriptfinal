import os
import django
from django.utils import timezone
from datetime import timedelta

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'serene_script.settings')
django.setup()

from django.contrib.auth.models import User
from diary.models import UserProfile, Template, Font

def fix_premium_users():
    # Get all premium users
    premium_profiles = UserProfile.objects.filter(is_premium=True)
    
    # Get premium templates and fonts
    premium_templates = Template.objects.filter(is_premium=True)
    premium_fonts = Font.objects.filter(is_premium=True)
    
    print(f"Found {premium_profiles.count()} premium users")
    print(f"Found {premium_templates.count()} premium templates")
    print(f"Found {premium_fonts.count()} premium fonts")
    
    # Fix each premium user
    for profile in premium_profiles:
        username = profile.user.username
        print(f"\nFixing premium user: {username}")
        
        # Ensure premium expiry is set
        if not profile.premium_expiry:
            profile.premium_expiry = timezone.now() + timedelta(days=365)
            print(f"  Set premium expiry for {username}")
        
        # Associate with premium templates
        template_count = 0
        for template in premium_templates:
            if template not in profile.premium_templates.all():
                profile.premium_templates.add(template)
                template_count += 1
        
        if template_count > 0:
            print(f"  Added {template_count} templates to {username}")
        else:
            print(f"  User {username} already has all premium templates")
            
        # Associate with premium fonts
        font_count = 0
        for font in premium_fonts:
            if font not in profile.premium_fonts.all():
                profile.premium_fonts.add(font)
                font_count += 1
        
        if font_count > 0:
            print(f"  Added {font_count} fonts to {username}")
        else:
            print(f"  User {username} already has all premium fonts")
        
        # Save profile
        profile.save()
    
    print("\nAll premium users have been fixed!")

if __name__ == "__main__":
    fix_premium_users() 