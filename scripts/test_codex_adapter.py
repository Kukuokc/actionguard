"""Behavior checks for the CLI boundary and source-bound compilation workflow."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT/'plugins/actionguard/skills/actionguard'
BASE = json.loads((SKILL/'references/example-request.json').read_text())


class AdapterTests(unittest.TestCase):
    def invoke(self, request=None, compiled=None, raw=None):
        with tempfile.TemporaryDirectory() as directory:
            cmd = [sys.executable, '-B', str(SKILL/'scripts/actionguard.py'),
                   'validate' if compiled is not None else 'check', '--request', '-']
            if compiled is not None:
                path = Path(directory)/'compiled.json'
                path.write_text(compiled if isinstance(compiled, str) else json.dumps(compiled))
                cmd += ['--compiled', str(path)]
            output = subprocess.run(cmd,input=raw if raw is not None else json.dumps(request or BASE),text=True,capture_output=True)
            self.assertEqual(output.stderr, '')
            return output.returncode,json.loads(output.stdout)

    def test_complete_and_cost(self):
        code,data=self.invoke()
        self.assertEqual(code,0);self.assertTrue(data['ready_for_execution'])
        self.assertEqual(data['cost'],'12');self.assertEqual(data['result']['field_sources']['n'][0]['quote'],'每组重复 4 次')

    def test_missing_count_abstains(self):
        req=copy.deepcopy(BASE);req['draft']='选择 A01 作为干预。'
        code,data=self.invoke(req)
        self.assertEqual(code,20);self.assertFalse(data['ready_for_execution'])
        self.assertEqual(data['result']['reason'],'missing_design_relevant_evidence')

    def test_compile_then_validate_and_reject_changed_choice(self):
        req=copy.deepcopy(BASE);req['draft']='选择学习率调整，每组重复四次。'
        code,data=self.invoke(req)
        self.assertEqual(code,10);self.assertFalse(data['ready_for_execution'])
        action=data['result']['action']
        code,validated=self.invoke(req,action)
        self.assertEqual(code,0);self.assertTrue(validated['ready_for_execution'])
        action['n']=5
        code,rejected=self.invoke(req,action)
        self.assertEqual(code,20);self.assertFalse(rejected['ready_for_execution'])
        self.assertEqual(rejected['result']['reason'],'compiler_modified_source_bound_choice')

    def test_budget_change_invalidates_old_compilation(self):
        req=copy.deepcopy(BASE);req['draft']='选择学习率调整，每组重复四次。'
        _,data=self.invoke(req);req['remaining']=1
        code,rejected=self.invoke(req,data['result']['action'])
        self.assertEqual(code,20);self.assertEqual(rejected['result']['reason'],'over_budget')

    def test_conflict_is_not_defaulted(self):
        req=copy.deepcopy(BASE);req['draft']='选择 A01 和 A02，每组重复 4 次。'
        code,data=self.invoke(req)
        self.assertEqual(code,20);self.assertEqual(data['result']['reason'],'conflicting_or_multiple_interventions')

    def test_invalid_configuration(self):
        for value in [-1,True,'NaN','Infinity']:
            req=copy.deepcopy(BASE);req['remaining']=value
            code,data=self.invoke(req)
            self.assertEqual(code,2);self.assertFalse(data['ready_for_execution'])

    def test_duplicate_json_keys_rejected(self):
        raw=json.dumps(BASE).replace('"remaining": 40','"remaining": 40, "remaining": 100')
        code,data=self.invoke(raw=raw)
        self.assertEqual(code,2);self.assertIn('Duplicate',data['error'])

    def test_explicit_revision_preserved(self):
        req=copy.deepcopy(BASE);req['draft']='选择 A01，每组重复 4 次。最终修正：选择 A02，每组重复 3 次。'
        code,data=self.invoke(req)
        self.assertEqual(code,0);self.assertEqual(data['result']['action']['arms'],['A02']);self.assertEqual(data['result']['action']['n'],3)

    def test_install_preserves_existing_skill(self):
        with tempfile.TemporaryDirectory() as directory:
            destination=Path(directory)/'actionguard'
            cmd=[sys.executable,'-B',str(ROOT/'plugins/actionguard/install_codex.py'),'--destination',str(destination)]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            (destination/'SKILL.md').write_text('custom user content')
            self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            self.assertEqual((destination/'SKILL.md').read_text(),'custom user content')


if __name__=='__main__':unittest.main()
