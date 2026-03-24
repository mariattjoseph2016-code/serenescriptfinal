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
            print(f"Updated {filepath}")
    except Exception as e:
        print(f"Error in {filepath}: {e}")

replacements = {
    "Serene Script": "Serene Script",
    "Serene_Script": "Serene_Script",
    "serene script": "serene script",
    "serene_script": "serene_script",
    "SERENE SCRIPT": "SERENE SCRIPT",
    "SERENE_SCRIPT": "SERENE_SCRIPT"
}

# Walk through the directory and update html, md, py, and txt files
for root, dirs, files in os.walk(r"c:\Users\DELL\Downloads\Serene_Script-main\Serene_Script-main"):
    if 'venv' in root or '.git' in root or '__pycache__' in root:
        continue
    for file in files:
        if file.endswith(('.html', '.md', '.py', '.txt')):
            filepath = os.path.join(root, file)
            replace_in_file(filepath, replacements)
