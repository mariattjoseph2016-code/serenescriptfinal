import os
import django

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'serene_script.settings')
django.setup()

from django.contrib.auth.models import User
from diary.models import UserProfile

# List all users
print("Users in the system:")
for user in User.objects.all():
    # Check if user has a profile
    has_profile = hasattr(user, 'userprofile')
    is_premium = has_profile and user.userprofile.is_premium
    
    print(f"- {user.username} (Email: {user.email})")
    print(f"  Has profile: {has_profile}")
    if has_profile:
        print(f"  Premium: {is_premium}")
    print("") 