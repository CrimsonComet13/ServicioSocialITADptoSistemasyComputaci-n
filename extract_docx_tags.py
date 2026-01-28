
from docxtpl import DocxTemplate
import re

def extract_tags(file_paths):
    for path in file_paths:
        print(f"\n--- Tags in {path} ---")
        try:
            doc = DocxTemplate(path)
            # Undeclared tags
            tags = doc.get_undeclared_template_variables()
            print("Detected tags:", sorted(list(tags)))
            
            # More aggressive search for anything between {{ }}
            # (Just in case docxtpl misses some due to overlap etc)
            import zipfile
            with zipfile.ZipFile(path, 'r') as z:
                xml_content = z.read('word/document.xml').decode('utf-8')
                raw_tags = re.findall(r'{{[^{}]*}}', xml_content)
                print("Raw {{ }} tags found:", sorted(list(set(raw_tags))))
                
        except Exception as e:
            print(f"Error reading {path}: {e}")

if __name__ == "__main__":
    extract_tags(['app/static/templates/reporte_bimestral.docx'])
