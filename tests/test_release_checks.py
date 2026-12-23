import hashlib
from pathlib import Path
import tempfile
from unittest import TestCase
from unittest.mock import patch
import verify_release as v


def fixture(*names):
    return dict(version='1.4.6',format='koa.doc-server.release.v1',files=[
        dict(path=n,size=1,sha256=hashlib.sha256(b'a').hexdigest()) for n in names])


class ReleaseChecks(TestCase):
    def test_all_differences(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/'one').write_bytes(b'a')
            (p/'two').write_bytes(b'b')
            rows=list(v.inspect(p,fixture('missing','two','one','ONE')))
            self.assertEqual([k for n,k in rows],['MISSING','MISMATCH','MATCH','DUPLICATE'])

    def test_unsafe_shapes(self):
        names=['../a','NUL','/a','d:foo','dir//a','b\\a','a/..','a/foo.','COM1.txt','x:bad']
        with patch.object(v,'ordinary',side_effect=AssertionError):
            self.assertEqual([s for _,s in v.inspect(Path.cwd(),fixture(*names))],['INVALID_PATH']*len(names))
            for doc in (None,{},fixture()):
                with self.assertRaises(ValueError):
                    list(v.inspect(Path.cwd(),doc))

    def test_exclusion_before_access(self):
        with patch.object(v,'ordinary',side_effect=AssertionError):
            self.assertEqual(list(v.inspect(Path.cwd(),fixture('snap/Skip/x'),['skip'])),[('row-1','OUT_OF_SCOPE')])
