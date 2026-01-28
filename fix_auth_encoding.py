
def fix_file(filepath):
    try:
        with open(filepath, 'rb') as f:
            content = f.read()
        
        # Check if null bytes exist
        if b'\x00' in content:
            print(f"Null bytes found in {filepath}. Fixing...")
            # Remove null bytes (simplistic fix for UTF-16LE append to UTF-8 file involving mostly ASCII)
            new_content = content.replace(b'\x00', b'')
            
            with open(filepath, 'wb') as f:
                f.write(new_content)
            print("File fixed.")
        else:
            print("No null bytes found.")
            
    except Exception as e:
        print(f"Error fixing file: {e}")

if __name__ == "__main__":
    fix_file('app/routes/auth.py')
