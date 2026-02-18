import sys
import os
from datetime import datetime
from collections import namedtuple

# Mock Objects
User = namedtuple('User', ['full_name', 'control_number', 'career'])
Project = namedtuple('Project', ['name', 'start_date', 'end_date'])

student = User(
    full_name="Maria Gonzalez",
    control_number="87654321",
    career="Ingeniería en Gestión Empresarial"
)

project = Project(
    name="Emprendimiento Social",
    start_date=datetime(2025, 2, 1),
    end_date=datetime(2025, 7, 31)
)

from app.utils import CartaAceptacionGenerator

print("Testing CartaAceptacionGenerator...")

try:
    template_path = 'app/static/templates/Carta_Aceptacion.docx'
    if not os.path.exists(template_path):
        print(f"Error: Template not found at {template_path}")
        sys.exit(1)

    stream = CartaAceptacionGenerator.generar_docx(student, project, template_path)
    
    output_path = 'test_carta_aceptacion.docx'
    with open(output_path, 'wb') as f:
        f.write(stream.read())
        
    print(f"Success! File generated at {output_path}")

except Exception as e:
    print(f"Error during generation: {e}")
    import traceback
    traceback.print_exc()
