import pkg_resources
import sys

def check_requirements(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        requirements = [line.strip() for line in f if line.strip() and not line.startswith('#')]
    
    missing = []
    installed = []
    
    for req in requirements:
        try:
            pkg_resources.require(req)
            installed.append(req)
        except pkg_resources.DistributionNotFound:
            missing.append(f"{req} (Not found)")
        except pkg_resources.VersionConflict as e:
            missing.append(f"{req} (Version conflict: {e})")
        except Exception as e:
            missing.append(f"{req} (Error: {e})")
            
    with open('req_check_result.txt', 'w', encoding='utf-8') as f:
        f.write("Installed:\n")
        f.write("\n".join(installed) + "\n\n")
        f.write("Missing or Conflict:\n")
        f.write("\n".join(missing) + "\n")

if __name__ == '__main__':
    check_requirements('requirements.txt')
