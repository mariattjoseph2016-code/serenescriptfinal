from django.db import migrations

def create_initial_data(apps, schema_editor):
    Template = apps.get_model('diary', 'Template')
    Font = apps.get_model('diary', 'Font')

    # Create default template
    default_template = Template.objects.create(
        name='Default Template',
        description='A clean and simple template for your diary entries.',
        is_premium=False
    )

    # Create default font
    default_font = Font.objects.create(
        name='Default Font',
        is_premium=False
    )

def remove_initial_data(apps, schema_editor):
    Template = apps.get_model('diary', 'Template')
    Font = apps.get_model('diary', 'Font')
    Template.objects.filter(name='Default Template').delete()
    Font.objects.filter(name='Default Font').delete()

class Migration(migrations.Migration):
    dependencies = [
        ('diary', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(create_initial_data, remove_initial_data),
    ] 