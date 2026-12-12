import unittest,json,subprocess,sys,tempfile
from pathlib import Path
from agentcli.__main__ import compile_spec,UI
class Tests(unittest.TestCase):
 def test_compile(self):
  self.assertEqual(len(compile_spec(json.loads(Path('examples/tasks.json').read_text()))['operations']),3)
 def test_invalid(self):
  with self.assertRaises(ValueError): compile_spec({})
 def test_ui(self):
  h=UI(); h.feed('<button aria-label="Save">Save</button>'); self.assertEqual(h.items[0]['status'],'unmapped')
 def test_generated(self):
  with tempfile.TemporaryDirectory() as d:
   out=Path(d)/'tasks.py'; subprocess.run([sys.executable,'-m','agentcli','convert','examples/tasks.json','--output',str(out)],check=True)
   r=subprocess.run([sys.executable,str(out),'--base-url','https://example.com','createtask','--body','{}'],capture_output=True,text=True,check=True); self.assertTrue(json.loads(r.stdout)['dry_run'])
