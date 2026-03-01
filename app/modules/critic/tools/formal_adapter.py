from typing import Dict, Any, Optional, List
import subprocess
import tempfile
import os
import logging

logger = logging.getLogger(__name__)


class FormalProverAdapter:
    def __init__(self, prover_type: str = "lean"):
        self.prover_type = prover_type
        self.prover_path = self._get_prover_path(prover_type)
    
    def _get_prover_path(self, prover_type: str) -> Optional[str]:
        paths = {
            "lean": "lean",
            "coq": "coqc",
            "isabelle": "isabelle"
        }
        return paths.get(prover_type)
    
    def verify_code(self, code: str) -> Dict[str, Any]:
        """
        Верификация кода доказательства через формальный проверщик.
        
        Args:
            code: Код доказательства на языке проверщика
            
        Returns:
            Результат верификации
        """
        if not self.prover_path:
            return {
                "success": False,
                "error": f"Prover {self.prover_type} not found",
                "details": []
            }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.lean', delete=False) as f:
            f.write(code)
            temp_file = f.name
        
        try:
            result = subprocess.run(
                [self.prover_path, temp_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            return {
                "success": result.returncode == 0,
                "error": result.stderr if result.returncode != 0 else None,
                "details": self._parse_error_output(result.stderr)
            }
            
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": "Verification timeout",
                "details": []
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "details": []
            }
        finally:
            if os.path.exists(temp_file):
                os.remove(temp_file)
    
    def _parse_error_output(self, stderr: str) -> List[Dict[str, Any]]:
        errors = []
        
        for line in stderr.split('\n'):
            if 'error' in line.lower():
                errors.append({
                    "line": self._extract_line_number(line),
                    "message": line,
                    "type": "formal_error"
                })
        
        return errors
    
    def _extract_line_number(self, error_line: str) -> int:
        # реализация зависит от формата ошибок проверщика
        return 0
    
    def is_available(self) -> bool:
        try:
            subprocess.run(
                [self.prover_path, "--version"],
                capture_output=True,
                timeout=5
            )
            return True
        except Exception:
            return False