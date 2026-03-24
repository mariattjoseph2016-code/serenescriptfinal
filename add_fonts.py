import os
import django

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'serene_script.settings')
django.setup()

from diary.models import Font

def add_additional_fonts():
    # New fonts to add
    new_fonts = [
        {'name': 'comic', 'is_premium': True},
        {'name': 'impact', 'is_premium': True},
        {'name': 'courier', 'is_premium': True},
        {'name': 'pacifico', 'is_premium': True}
    ]
    
    # Add each font if it doesn't exist
    for font_data in new_fonts:
        name = font_data['name']
        if not Font.objects.filter(name=name).exists():
            Font.objects.create(
                name=name,
                is_premium=font_data['is_premium'],
                font_file=None  # No font file needed as styles are in the template
            )
            print(f"Added font: {name}")
        else:
            print(f"Font already exists: {name}")
    
    # List all fonts
    print("\nAll fonts in database:")
    for font in Font.objects.all():
        print(f"- {font.name} (Premium: {font.is_premium})")

if __name__ == "__main__":
    add_additional_fonts() 