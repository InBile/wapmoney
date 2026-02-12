import os
import json
import hmac
import hashlib
from flask import current_app


LICENSE_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'instance', 'license.json')

DEFAULT_OWNER = {
    "name": "Roman Salvador Ona Bile",
    "phone": "555558213",
    "id_number": "1165101",
    "country": "guinea ecuatorial"
}


def _compute_signature(owner_data: dict, salt: str) -> str:
    payload = f"{owner_data.get('name','')}|{owner_data.get('phone','')}|{owner_data.get('id_number','')}|{owner_data.get('country','')}"
    return hmac.new(salt.encode('utf-8'), payload.encode('utf-8'), hashlib.sha256).hexdigest()


def ensure_license_file(salt: str):
    """Crea un archivo de licencia en `instance/license.json` si no existe (uso local)."""
    try:
        os.makedirs(os.path.dirname(LICENSE_PATH), exist_ok=True)
        if not os.path.exists(LICENSE_PATH):
            owner = DEFAULT_OWNER
            sig = _compute_signature(owner, salt)
            data = {"owner": owner, "signature": sig}
            with open(LICENSE_PATH, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return True
        return True
    except Exception as e:
        try:
            current_app.logger.exception(f"Error creando license file: {e}")
        except Exception:
            pass
        return False


def verify_license(salt: str) -> bool:
    """Verifica que el archivo de licencia sea válido. Devuelve True si es válido."""
    try:
        if not os.path.exists(LICENSE_PATH):
            # Intentar crear uno por defecto (solo local)
            ensure_license_file(salt)

        with open(LICENSE_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
        owner = data.get('owner', {})
        signature = data.get('signature', '')
        expected = _compute_signature(owner, salt)
        return hmac.compare_digest(signature, expected)
    except Exception as e:
        try:
            current_app.logger.exception(f"Error verificando licencia: {e}")
        except Exception:
            pass
        return False
