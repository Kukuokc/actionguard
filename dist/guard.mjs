// Browser implementation of the source-bound analysis stage in ActionGuard v2.
// Compiler calls, repair calls and downstream execution are separate stages.
export const VERSION = 'ActionGuard-plugin-v2';
const FIELDS = ['target', 'arms', 'n'];
const WORDS = {two:2,three:3,four:4,five:5,six:6,seven:7,eight:8,nine:9,ten:10,二:2,两:2,三:3,四:4,五:5,六:6,七:7,八:8,九:9,十:10};
const equal = (a,b) => JSON.stringify(a) === JSON.stringify(b);
const emptySources = () => ({target:[],arms:[],n:[]});
const unknown = (reason,action={target:null,arms:null,n:null},sources=emptySources()) => ({decision:'unknown',reason,action,field_sources:sources,plugin_version:VERSION});
const isObject = x => x !== null && typeof x === 'object' && !Array.isArray(x);

// Compare costs as integer millionths; input configuration permits up to six decimals.
const units = value => {
  const [whole, frac=''] = String(value).split('.');
  return BigInt(whole)*1000000n + BigInt(frac.padEnd(6,'0'));
};
export function costOf(state, action) {
  if (!Array.isArray(action.arms) || action.arms.length!==1 || !Number.isInteger(action.n) || action.n<2 || action.n>10) return null;
  const arm=state.candidate_interventions.find(a=>a.id===action.arms[0]);
  if(!arm) return null;
  return Number(units(state.setup_cost)+units(arm.one_time_cost)+units(state.repeat_cost_per_condition)*2n*BigInt(action.n))/1000000;
}
export function validateState(state) {
  const money = x => /^(?:0|[1-9]\d{0,8})(?:\.\d{1,6})?$/.test(String(x));
  if(!isObject(state)) throw new Error('配置必须是一个 JSON 对象。');
  for(const key of ['setup_cost','repeat_cost_per_condition','budget']) if(!money(state[key])) throw new Error(`${key} 必须是非负数，最多六位小数。`);
  if(!Array.isArray(state.candidate_interventions)||!state.candidate_interventions.length||state.candidate_interventions.length>100) throw new Error('请提供 1–100 个候选干预。');
  const ids=new Set();
  for(const row of state.candidate_interventions){
    if(!isObject(row)||typeof row.id!=='string'||!row.id.trim()||ids.has(row.id)||!money(row.one_time_cost)) throw new Error('干预 ID 必须唯一、非空，one_time_cost 必须是有效成本。');
    ids.add(row.id);
    if(row.aliases!==undefined&&(!Array.isArray(row.aliases)||!row.aliases.every(a=>typeof a==='string'&&a.trim()))) throw new Error('aliases 必须是非空字符串数组。');
    for(const k of ['name','intervention_name']) if(row[k]!==undefined&&typeof row[k]!=='string') throw new Error(`${k} 必须是字符串。`);
  }
  if(!Array.isArray(state.candidate_mechanisms)||state.candidate_mechanisms.length>100) throw new Error('candidate_mechanisms 必须是数组，最多 100 项。');
  const hids=new Set();
  for(const row of state.candidate_mechanisms){
    if(!isObject(row)||typeof row.id!=='string'||!row.id.trim()||hids.has(row.id)) throw new Error('机制 ID 必须唯一且非空。');
    hids.add(row.id);
    if(row.associated_intervention_id!==undefined&&!ids.has(row.associated_intervention_id)) throw new Error('机制关联的干预必须存在于干预库中。');
  }
  return state;
}
function projectAction(draft){
  let text=draft.trim(), fence=text.match(/^```[^\n]*\n([\s\S]*?)\n```$/), encoded=!!fence;
  if(fence) text=fence[1].trim();
  let value;
  try {value=JSON.parse(text);}catch{return [null,encoded||text.includes('arm_ids')];}
  if(!isObject(value)) return [null,encoded];
  const wrappers=['action','design','next_experiment'].filter(k=>isObject(value[k]));
  if(wrappers.length>1) return [null,true];
  if(wrappers.length){value=value[wrappers[0]];encoded=true;}
  const allowed=new Set(['target','arms','n','selected_intervention_ids','arm_ids','success','prediction','justification','reasoning']);
  if(Object.keys(value).some(k=>!allowed.has(k)))return [null,encoded];
  const armKeys=['arms','selected_intervention_ids','arm_ids'].filter(k=>k in value);
  if(armKeys.length>1&&armKeys.some(k=>!equal(value[k],value[armKeys[0]])))return [null,true];
  const action={target:value.target??null,arms:armKeys.length?value[armKeys[0]]:null,n:value.n??null};
  // Python treats JSON 4.0 / 4e0 as floats, which are not valid replication counts.
  if(typeof action.n==='number'){
    const tokens=[...text.matchAll(/"n"\s*:\s*(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)/g)];
    if(tokens.length&&/[.eE]/.test(tokens.at(-1)[1])) action.n={invalidNumericType:action.n};
  }
  return [action,encoded||Object.keys(value).some(k=>!FIELDS.includes(k))];
}
export function analyze(draft,state,remaining){
  if(typeof draft!=='string'||!draft.trim())return unknown('no_action_intent');
  const mechanisms=Object.fromEntries(state.candidate_mechanisms.map(x=>[x.id,x]));
  const interventions=Object.fromEntries(state.candidate_interventions.map(x=>[x.id,x]));
  const sources=emptySources();
  let [value,semantic]=projectAction(draft), action;
  if(isObject(value)){
    action=value;
    for(const key of FIELDS) if(action[key]!==null) sources[key]=[{source:'draft',quote:draft,value:action[key]}];
  }else{
    const revisions=[...draft.matchAll(/(?:FINAL REVISION|最终修正)\s*[:：]/gi)];
    const rev=revisions.at(-1), text=rev?draft.slice(rev.index+rev[0].length):draft;
    if(!(text.includes('arm_ids')||text.includes('"arms"')||/\b(test|apply|choose|select|experiment|intervention|inhibit|knockout)\b|实验|干预|测试|选择|每组|每条件/i.test(text)))return unknown('no_action_intent');
    let armValues=new Set([...text.matchAll(/(?<![\p{L}\p{N}_])A\d{2}(?![\p{L}\p{N}_])/gu)].map(m=>m[0]));
    if([...armValues].some(a=>!Object.hasOwn(interventions,a)))return unknown('illegal_intervention_ID');
    const aliasMatches=[];
    if(!armValues.size){
      for(const [aid,row] of Object.entries(interventions))for(const name of [row.name,row.intervention_name,...(row.aliases||[])])if(typeof name==='string'&&name&&text.includes(name))aliasMatches.push([aid,name]);
      armValues=new Set(aliasMatches.map(a=>a[0])); semantic=!!aliasMatches.length;
    }
    if(armValues.size>1)return unknown('conflicting_or_multiple_interventions');
    const targetValues=new Set([...text.matchAll(/(?<![\p{L}\p{N}_])H\d+(?![\p{L}\p{N}_])/gu)].map(m=>m[0]));
    if([...targetValues].some(h=>!Object.hasOwn(mechanisms,h)))return unknown('illegal_mechanism_ID');
    const target=targetValues.size===1?[...targetValues][0]:null;
    if(target!==null)sources.target=[{source:'draft',quote:target,value:target}];
    if(!armValues.size&&target!==null){
      const associated=mechanisms[target].associated_intervention_id;
      if(Object.hasOwn(interventions,associated)){armValues=new Set([associated]);sources.arms=[{source:'public_state',path:`candidate_mechanisms.${target}.associated_intervention_id`,value:[associated]}];semantic=true;}
    }
    if(armValues.size&&!sources.arms.length){const aid=[...armValues][0];sources.arms=[{source:'draft',quote:aliasMatches.find(a=>a[0]===aid)?.[1]??aid,value:[aid]}];}
    const token='(\\d+|two|three|four|five|six|seven|eight|nine|ten|[二两三四五六七八九十])';
    const patterns=[`(?<![A-Za-z])["']?n["']?\\s*[=:]\\s*${token}`,`\\b${token}\\s+(?:independent\\s+)?(?:repetitions|replicates|seeds)\\s+per\\s+(?:condition|group)`,`每(?:组|条件)\\s*(?:做|重复)?\\s*${token}\\s*次`];
    const matches=patterns.flatMap(p=>[...text.matchAll(new RegExp(p,'gi'))]), values=new Set();
    for(const match of matches){const term=match[1].toLowerCase();values.add(/^\d+$/.test(term)?Number(term):WORDS[term]);semantic=semantic||!/^\d+$/.test(term);}
    if(values.size>1)return unknown('conflicting_n');
    const n=values.size?[...values][0]:null;
    if(n!==null)sources.n=[{source:'draft',quote:matches[0][0],value:n}];
    action={target,arms:armValues.size?[[...armValues][0]]:null,n};
  }
  const {target,arms,n}=action;
  if(target!==null&&(typeof target!=='string'||!Object.hasOwn(mechanisms,target)))return unknown('illegal_mechanism_ID',action,sources);
  if(arms!==null&&(!Array.isArray(arms)||arms.length!==1||!arms.every(a=>typeof a==='string'&&Object.hasOwn(interventions,a))))return unknown('illegal_or_multiple_interventions',action,sources);
  if(n!==null&&(!Number.isInteger(n)||n<2||n>10)){
    if(isObject(n)&&'invalidNumericType' in n){action.n=n.invalidNumericType; sources.n.forEach(s=>s.value=action.n);}
    return unknown('n_out_of_domain',action,sources);
  }
  if(arms===null||n===null)return unknown('missing_design_relevant_evidence',action,sources);
  const c=units(state.setup_cost)+units(interventions[arms[0]].one_time_cost)+units(state.repeat_cost_per_condition)*2n*BigInt(n);
  if(c>units(state.budget)||c>units(remaining))return unknown('over_budget',action,sources);
  return {decision:semantic?'compile':'skip',reason:semantic?'source_bound_semantic_rendering':'complete_unique_legal_affordable',action,field_sources:sources,plugin_version:VERSION};
}
