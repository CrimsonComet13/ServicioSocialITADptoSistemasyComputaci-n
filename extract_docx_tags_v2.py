
import zipfile
import re
from lxml import etree

def extract_all_tags(docx_path):
    print(f"Checking: {docx_path}")
    try:
        with zipfile.ZipFile(docx_path, 'r') as z:
            xml_content = z.read('word/document.xml')
            tree = etree.fromstring(xml_content)
            
            # Concatenate all text nodes in order
            # This handles tags fragmented by Word formatting
            full_text = "".join(tree.xpath("//w:t/text()", namespaces={'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}))
            
            # Find all {{ ... }} and {% ... %} patterns
            tags = re.findall(r'{{(.*?)}}|{%(.*?)%}', full_text)
            
            # Flatten list and remove empty matches
            all_logic = []
            for t1, t2 in tags:
                if t1: all_logic.append(t1.strip())
                if t2: all_logic.append(t2.strip())
            
            unique_logic = sorted(list(set(all_logic)))
            
            print(f"Found {len(unique_logic)} unique logic/variable blocks:")
            for item in unique_logic:
                print(f"  - {item}")
            
            # Specifically check for evaluation-like items
            eval_items = [t for t in unique_logic if any(sub in t for sub in ['est', 'resp', 'ae', 'er', 'e_', 'r_'])]
            print(f"\nPotential evaluation logic ({len(eval_items)}):")
            for item in eval_items:
                print(f"  - {item}")

    except Exception as e:
        print(f"Error: {e}")

import sys

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else 'app/static/templates/reporte_bimestral.docx'
    extract_all_tags(path)
