import os
import json
from datetime import datetime
from threading import Lock

class TemplateManager:
    _instance = None
    _lock = Lock()
    
    CONFIG_PATH = 'app/static/config/templates.json'
    
    # Mapping of logical names to their config keys
    TEMPLATE_TYPES = {
        'solicitud': 'oficio_solicitud',
        'aceptacion': 'oficio_aceptacion',
        'bimestral': 'reporte_bimestral',
        'final': 'reporte_final',
        'carta_terminacion': 'carta_terminacion'
    }
    
    # Defaults in case config file doesn't exist
    DEFAULTS = {
        'oficio_solicitud': 'oficio_solicitud.docx',
        'oficio_aceptacion': 'Carta_Aceptacion.docx',
        'reporte_bimestral': 'reporte_bimestral.docx',
        'reporte_final': 'Reporte_Final.docx',
        'carta_terminacion': 'Carta_Terminacion.docx'
    }

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(TemplateManager, cls).__new__(cls)
                    cls._instance._ensure_config_exists()
        return cls._instance

    def _ensure_config_exists(self):
        """Creates default config file if it doesn't exist."""
        base_dir = os.path.dirname(self.CONFIG_PATH)
        if not os.path.exists(base_dir):
            os.makedirs(base_dir, exist_ok=True)
            
        if not os.path.exists(self.CONFIG_PATH):
            with open(self.CONFIG_PATH, 'w') as f:
                json.dump(self.DEFAULTS, f, indent=4)

    def get_current_template(self, template_type):
        """
        Returns the current active filename for a given template type.
        template_type: one of 'solicitud', 'aceptacion', 'bimestral', 'final'
        """
        key = self.TEMPLATE_TYPES.get(template_type)
        if not key:
            return None
            
        try:
            with open(self.CONFIG_PATH, 'r') as f:
                config = json.load(f)
                return config.get(key, self.DEFAULTS.get(key))
        except Exception:
            return self.DEFAULTS.get(key)

    def update_template(self, template_key, filename):
        """
        Updates the active template for a specific key.
        template_key: one of 'oficio_solicitud', 'oficio_aceptacion', etc.
        """
        try:
            config = {}
            if os.path.exists(self.CONFIG_PATH):
                with open(self.CONFIG_PATH, 'r') as f:
                    config = json.load(f)
            
            config[template_key] = filename
            
            with open(self.CONFIG_PATH, 'w') as f:
                json.dump(config, f, indent=4)
            return True
        except Exception as e:
            print(f"Error updating template config: {e}")
            return False

    def get_template_path(self, filename):
        """Returns the full path to a template file."""
        return os.path.join('app/static/templates', filename)
