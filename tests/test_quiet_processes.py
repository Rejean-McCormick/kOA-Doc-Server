import ast
import unittest
from pathlib import Path
from unittest.mock import patch
from koa_docserver import process_windows as quiet

class QuietTests(unittest.TestCase):
    def test_windows_flag(self):
        with patch.object(quiet.os,'name','nt'), patch.object(quiet.subprocess,'CREATE_NO_WINDOW',0x08000000,create=True):
            self.assertEqual(quiet.quiet_process_kwargs(),{'creationflags':0x08000000})
    def test_posix_no_windows_flags(self):
        with patch.object(quiet.os,'name','posix'):
            self.assertEqual(quiet.quiet_process_kwargs(),{})
    def test_all_local_subprocess_calls_use_quiet_flags(self):
        root=Path(__file__).resolve().parents[1]; count=0
        for f in [*(root/'koa_docserver').glob('*.py'),root/'MULTiSmartDump/Profil_Reprise_kOA/reprise.py']:
            for n in ast.walk(ast.parse(f.read_text(encoding='utf-8'))):
                if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name) and n.func.value.id=='subprocess' and n.func.attr in ('run','Popen','check_output','check_call'):
                    count+=1
                    self.assertTrue(any(k.arg is None and isinstance(k.value,ast.Call) and isinstance(k.value.func,ast.Name) and k.value.func.id=='quiet_process_kwargs' for k in n.keywords),str(f)+':'+str(n.lineno))
        self.assertGreaterEqual(count,8)
