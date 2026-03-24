import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'serene_script.settings')
django.setup()

from diary.models import Template, Font

def add_premium_items():
    # Define 4 premium templates
    templates = [
        {'name': 'minimalist', 'description': 'Elegant and spacious.'},
        {'name': 'vintage', 'description': 'Classic look with decorative borders.'},
        {'name': 'modern', 'description': 'Contemporary design with 3D effects.'},
        {'name': 'dark_mode', 'description': 'Sleek dark mode template.'},
    ]

    for data in templates:
        Template.objects.update_or_create(
            name=data['name'],
            defaults={'description': data['description'], 'is_premium': True}
        )
    print("Added 4 premium templates.")

    # Define 4 premium fonts
    fonts = [
        {'name': 'playfair'},
        {'name': 'roboto-slab'},
        {'name': 'merriweather'},
        {'name': 'dancing'},
    ]

    for data in fonts:
        Font.objects.update_or_create(
            name=data['name'],
            defaults={'is_premium': True}
        )
    print("Added 4 premium fonts.")

if __name__ == '__main__':
    add_premium_items()
