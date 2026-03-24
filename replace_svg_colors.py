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
    "#81ecec": "#e3d2be"
}

# Apply to static/css files
img_dir = r"c:\Users\DELL\Downloads\Memoir_Nest-main\Memoir_Nest-main\static\images"
for file in os.listdir(img_dir):
    if file.endswith('.svg'):
        replace_in_file(os.path.join(img_dir, file), color_replacements)
