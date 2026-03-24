import os

def replace_in_file(filepath, replacements):
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        original = content
        for old, new in replacements.items():
            content = content.replace(old, new)
            
        if original != content:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"Updated colors in {filepath}")
    except Exception as e:
        print(f"Error in {filepath}: {e}")

color_replacements = {
    "#6c5ce7": "#5f8a8b",
    "108, 92, 231": "95, 138, 139",
    "#a8a4e9": "#8daeaa",
    "#5c4dd4": "#4e7172",
    "#9691e3": "#7da3a0",
    "#00cec9": "#c9b7a1",
    "0, 206, 201": "201, 183, 161",
    "#81ecec": "#e3d2be",
    "#00b894": "#8a9e8b",  # success alert to softer green
    "#d63031": "#bd7b7b",  # error alert to softer red
    "#ff7675": "#d99c9c"
}

# Apply to static/css files
css_dir = r"c:\Users\DELL\Downloads\Memoir_Nest-main\Memoir_Nest-main\static\css"
for file in os.listdir(css_dir):
    if file.endswith('.css'):
        replace_in_file(os.path.join(css_dir, file), color_replacements)
