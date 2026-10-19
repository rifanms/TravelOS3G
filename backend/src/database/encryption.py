from cryptography.fernet import Fernet
from pathlib import Path
from typing import Optional
import os

class EncryptionManager:
    def __init__(self, key_path: Optional[str] = None):
        if key_path is None:
            backend_dir = Path(__file__).parent.parent.parent
            key_path = backend_dir / 'data' / '.key'
        else:
            key_path = Path(key_path)
        self.key_path = key_path
        self._fernet: Optional[Fernet] = None
    
    def _ensure_key_exists(self) -> None:
        if not self.key_path.exists():
            self.key_path.parent.mkdir(parents=True, exist_ok=True)
            key = Fernet.generate_key()
            self.key_path.write_bytes(key)
            if os.name != 'nt':
                try:
                    os.chmod(self.key_path, 0o600)
                except PermissionError:
                    pass
    
    def _load_key(self) -> bytes:
        self._ensure_key_exists()
        return self.key_path.read_bytes()
    
    @property
    def fernet(self) -> Fernet:
        if self._fernet is None:
            key = self._load_key()
            self._fernet = Fernet(key)
        return self._fernet
    
    def encrypt(self, data: str) -> bytes:
        if not data:
            return b''
        return self.fernet.encrypt(data.encode('utf-8'))
    
    def decrypt(self, encrypted_data: bytes) -> str:
        if not encrypted_data:
            return ''
        decrypted_bytes = self.fernet.decrypt(encrypted_data)
        return decrypted_bytes.decode('utf-8')
    
    def encrypt_dict(self, data: dict) -> bytes:
        import json
        json_str = json.dumps(data)
        return self.encrypt(json_str)
    
    def decrypt_dict(self, encrypted_data: bytes) -> dict:
        import json
        json_str = self.decrypt(encrypted_data)
        return json.loads(json_str)


_encryption_manager: Optional[EncryptionManager] = None

def get_encryption_manager() -> EncryptionManager:
    global _encryption_manager
    if _encryption_manager is None:
        _encryption_manager = EncryptionManager()
    return _encryption_manager
