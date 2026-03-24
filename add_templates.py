import os
import django

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'serene_script.settings')
django.setup()

from diary.models import Template, Font

def add_templates():
    # Clear existing templates
    Template.objects.all().delete()
    
    # Create templates
    templates = [
        {'name': 'default', 'description': 'Clean and professional layout with subtle gradients.', 'is_premium': False},
        {'name': 'minimalist', 'description': 'Elegant and spacious design with focus on content.', 'is_premium': True},
        {'name': 'vintage', 'description': 'Classic look with decorative borders and aged paper texture.', 'is_premium': True},
        {'name': 'modern', 'description': 'Contemporary design with 3D effects and smooth transitions.', 'is_premium': True},
    ]
    
    for template_data in templates:
        Template.objects.create(
            name=template_data['name'],
            description=template_data['description'],
            is_premium=template_data['is_premium'],
            css_file=None  # No CSS file needed as styles are in the template
        )
    
    print(f"Added {len(templates)} templates to the database")
    
def add_fonts():
    # Clear existing fonts
    Font.objects.all().delete()
    
    # Create fonts
    fonts = [
        {'name': 'default', 'is_premium': False},
        {'name': 'playfair', 'is_premium': True},
        {'name': 'roboto-slab', 'is_premium': True},
        {'name': 'merriweather', 'is_premium': True},
        {'name': 'dancing', 'is_premium': True},
    ]
    
    for font_data in fonts:
        Font.objects.create(
            name=font_data['name'],
            is_premium=font_data['is_premium'],
            font_file=None  # No font file needed as styles are in the template
        )
    
    print(f"Added {len(fonts)} fonts to the database")

if __name__ == "__main__":
    add_templates()
    add_fonts()
    
    # Print all templates and fonts
    print("\nTemplates in database:")
    for t in Template.objects.all():
        print(f"- {t.name} (Premium: {t.is_premium})")
        
    print("\nFonts in database:")
    for f in Font.objects.all():
        print(f"- {f.name} (Premium: {f.is_premium})") 