"""Offline checks for the shared report and the public demo."""
import base64
import hashlib
import json
import re
import shutil
import subprocess
import unittest

from report import render


class ReportTests(unittest.TestCase):
    def test_payload_is_data_and_executable_blocks_match_csp(self):
        hostile = '</script><img src=x onerror="throw 1"><script>'
        data = {"demo": False, "tasks": [{"answer": hostile, "previews": {"x.html": hostile}}]}
        html = render(data)
        self.assertNotIn(hostile, html)
        payload = re.search(r'id="records">(.*?)</script>', html, re.S).group(1)
        self.assertEqual(json.loads(payload), data)
        self.assertIn("default-src 'none'", html)
        self.assertNotIn("'unsafe-inline'", html)
        self.assertNotIn("'unsafe-eval'", html)
        self.assertNotRegex(html, r'<(?:script|link|img)\b[^>]*(?:src|href)=')
        for tag in ("script", "style"):
            body, = re.findall(f"<{tag}>(.*?)</{tag}>", html, re.S)
            digest = base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()
            self.assertIn(f"{tag}-src 'sha256-{digest}'", html)

    @unittest.skipUnless(shutil.which("node"), "Optional JavaScript engine not installed")
    def test_text_and_file_deliveries_do_not_overlap(self):
        html = render({"demo": True})
        selector = re.search(r"^function deliveries\(j\).*?^}", html, re.M | re.S).group()
        script = """
const assert=require('node:assert/strict');
const done={mode:'task',status:'completed',answer:'A complete report',files:[]};
assert.deepEqual(deliveries(done),[{j:done,text:true}]);
const files={...done,files:['one.md','two.csv']};
assert.deepEqual(deliveries(files),files.files.map(file=>({j:files,file})));
for (const status of ['question','queued','running','failed','uncertain','cancelled'])
  assert.deepEqual(deliveries({...done,status}),[]);
for (const patch of [{mode:'review'},{mode:'discuss'},{question:'More?'},{answer:' '},{answer:'',detail:'done'}])
  assert.deepEqual(deliveries({...done,...patch}),[]);
"""
        subprocess.run([shutil.which("node"), "-e", selector + script], check=True, timeout=10)
