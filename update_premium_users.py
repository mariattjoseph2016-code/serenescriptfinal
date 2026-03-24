import os
import django

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'serene_script.settings')
django.setup()

from diary.models import UserProfile, Font

def update_premium_users():
    # Get all premium users
    premium_profiles = UserProfile.objects.filter(is_premium=True)
    
    # Get all premium fonts
    premium_fonts = Font.objects.filter(is_premium=True)
    
    print(f"Found {premium_profiles.count()} premium users")
    print(f"Found {premium_fonts.count()} premium fonts")
    
    # Update each premium user
    for profile in premium_profiles:
        username = profile.user.username
        print(f"\nUpdating premium user: {username}")
        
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
    
    print("\nAll premium users have been updated!")

if __name__ == "__main__":
    update_premium_users() 