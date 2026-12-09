import {analyze,validateState} from '../dist/guard.mjs';
import {spawnSync} from 'node:child_process';
import assert from 'node:assert/strict';
const state={candidate_mechanisms:[{id:'H1',associated_intervention_id:'A01'},{id:'H2',associated_intervention_id:'A02'}],candidate_interventions:[{id:'A01',name:'优化器替换',aliases:['更换优化器'],one_time_cost:2},{id:'A02',name:'学习率调整',aliases:['调整学习率'],one_time_cost:3},{id:'A03',name:'增加正则化',aliases:['加强正则化'],one_time_cost:4}],setup_cost:2,repeat_cost_per_condition:1,budget:40};
const drafts=[
  '', '你好', '选择 A01 作为干预，每组重复 4 次。',
  '选择 A01 作为干预，观察实验结果。','选择 A01 和 A02 作为干预，每组重复 4 次。',
  '选择学习率调整作为干预，每组重复四次。','选择 A01 作为干预，每组重复 8 次。',
  '选择 A01，每组重复 4 次。\n最终修正：选择 A02，每组重复 3 次。',
  'Choose A01, n=4.', 'Choose A01, four independent replicates per group.',
  'Choose H1, n=4.', 'Choose H9, n=4.', 'Choose A99, n=4.',
  'Choose A01, n=4. n=6.', 'Choose A01, n=11.', '选择 A01，每组重复两次。',
  'Choose A01, n=0.', 'Choose A01, n=1.', 'Choose A01, n=10.',
  'Choose A01, n=4. FINAL REVISION: Choose A02, n=5.',
  '{"target":null,"arms":["A01"],"n":4}',
  '{"action":{"target":"H1","arm_ids":["A01"],"n":4}}',
  '```json\n{"target":null,"arms":["A01"],"n":4}\n```',
  '{"arms":["A01"],"n":4.0}', '{"arms":["A01"],"n":4e0}',
  '{"arms":["A01"],"n":true}', '{"arms":["A01"],"n":"4"}',
  '{"arms":"A01","n":4}', '{"arms":[],"n":4}', '{"arms":["A01","A02"],"n":4}',
  '{"arms":["A01"],"n":null}', '{"n":4}', '{"target":"H9","arms":["A01"],"n":4}',
  '{"arms":["A01"],"n":4,"justification":"visible choice"}',
  '{"arms":["A01"],"arm_ids":["A01"],"n":4}',
  'Choose A01, n=4. H1 or H2.', '选择优化器替换，每组重复 4 次。',
  '选择 A01，每条件做 3 次。', 'Select A01, three repetitions per condition.',
  '<script>alert(1)</script> 选择 A01，每组重复 4 次。'
];
const cases=[];
for(const draft of drafts)for(const remaining of [0,10,12,40])cases.push({draft,state,remaining});
for(const n of [2,3,4,10])for(const remaining of ['0.3','0.9','1.0','1.1'])cases.push({draft:`Choose A01, n=${n}`,state:{...state,candidate_mechanisms:[state.candidate_mechanisms[0]],setup_cost:'0.1',repeat_cost_per_condition:'0.1',budget:'1.1',candidate_interventions:[{id:'A01',name:'优化器替换',aliases:[],one_time_cost:'0.2'}]},remaining});
const python=process.env.ACTIONGUARD_PYTHON||(process.platform==='darwin'?'/usr/bin/python3':'python3');
const py=spawnSync(python,['-B','-c',`import sys,json\nsys.path.insert(0,'reference')\nfrom actionguard_v2 import analyze\ncases=json.load(sys.stdin)\nprint(json.dumps([analyze(x['draft'],x['state'],x['remaining']) for x in cases],ensure_ascii=False))`],{cwd:new URL('..',import.meta.url),input:JSON.stringify(cases),encoding:'utf8',maxBuffer:5000000});
if(py.status!==0)throw new Error(py.stderr||String(py.error));
const expected=JSON.parse(py.stdout);
for(let i=0;i<cases.length;i++){const c=cases[i];validateState(c.state);assert.deepEqual(analyze(c.draft,c.state,c.remaining),expected[i],`Case ${i}: ${c.draft}; budget ${c.remaining}`);}
assert.throws(()=>validateState({...state,setup_cost:-1}));
assert.throws(()=>validateState({...state,candidate_interventions:[...state.candidate_interventions,state.candidate_interventions[0]]}));
console.log(`PASS: ${cases.length} browser/Python parity cases; invalid configuration rejected.`);
