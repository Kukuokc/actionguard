import {analyze,validateState,costOf} from './guard.mjs';
const $=id=>document.getElementById(id);
export const DEFAULT_STATE={
  candidate_mechanisms:[{id:'H1',associated_intervention_id:'A01'},{id:'H2',associated_intervention_id:'A02'}],
  candidate_interventions:[
    {id:'A01',name:'优化器替换',aliases:['更换优化器'],one_time_cost:2},
    {id:'A02',name:'学习率调整',aliases:['调整学习率'],one_time_cost:3},
    {id:'A03',name:'增加正则化',aliases:['加强正则化'],one_time_cost:4}
  ],setup_cost:2,repeat_cost_per_condition:1,budget:40
};
const EXAMPLES={
  complete:{draft:'选择 A01 作为干预，每组重复 4 次。',remaining:40},
  missing:{draft:'选择 A01 作为干预，观察实验结果。',remaining:40},
  conflict:{draft:'选择 A01 和 A02 作为干预，每组重复 4 次。',remaining:40},
  compile:{draft:'选择学习率调整作为干预，每组重复四次。',remaining:40},
  budget:{draft:'选择 A01 作为干预，每组重复 8 次。',remaining:10},
  revision:{draft:'选择 A01，每组重复 4 次。\n最终修正：选择 A02，每组重复 3 次。',remaining:40}
};
let state=structuredClone(DEFAULT_STATE),result=null,hasCustomConfig=false,toastTimer;
function toast(message){$('toast').textContent=message;$('toast').hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('toast').hidden=true,3500);}
function stale(){result=null;$('empty-result').hidden=false;$('result-content').hidden=true;$('result-tag').textContent='等待校验';$('char-count').textContent=`${$('draft').value.length} 字`;$('input-error').textContent='';}
function renderLibrary(){
  $('library-chips').replaceChildren();
  for(const arm of state.candidate_interventions){const chip=document.createElement('span');chip.textContent=`${arm.id} · ${arm.name||arm.intervention_name||'自定义干预'}`;$('library-chips').append(chip);}
  $('budget-cap').textContent=`单次上限 ${state.budget}`;
  $('config-label').textContent=hasCustomConfig?'自定义干预库':'示例干预库';
}
const REASONS={
  no_action_intent:['未识别到实验动作','请写明要选择的干预与每组重复次数，例如“选择 A01，每组重复 4 次”。'],
  illegal_intervention_ID:['干预 ID 不在配置中','请使用当前干预库中的 ID，或在配置中添加你的候选干预。'],
  conflicting_or_multiple_interventions:['存在多个干预选择','当前契约只接受一个干预。请保留最终选择，或用“最终修正：”明确新的决定。'],
  illegal_or_multiple_interventions:['干预字段不合法','arms 应为只包含一个合法干预 ID 的数组，例如 ["A01"]。'],
  illegal_mechanism_ID:['机制 ID 不在配置中','target 可以为空；提供机制 ID 时，它必须出现在当前候选机制配置中。'],
  conflicting_n:['重复次数有冲突','草稿中出现了不同的重复次数。请明确最终选择。'],
  n_out_of_domain:['重复次数超出取值范围','n 必须是 2–10 之间的整数。JSON 中请使用整数写法，例如 4。'],
  missing_design_relevant_evidence:['缺少必要字段','需要有依据的干预身份和重复次数。请补充缺失的信息。'],
  over_budget:['当前预算不足','动作成本超过单次预算上限或剩余预算。请修改动作或预算配置。']
};
function showTab(name){for(const id of ['fields','json']){const active=id===name;$(`${id}-tab`).setAttribute('aria-selected',String(active));$(`${id}-tab`).tabIndex=active?0:-1;$(`${id}-view`).hidden=!active;}}
function run(){
  const remaining=$('remaining').value.trim();
  if(!/^(?:0|[1-9]\d{0,8})(?:\.\d{1,6})?$/.test(remaining)){$('input-error').textContent='剩余预算须为非负数，最多六位小数。';$('remaining').focus();return;}
  $('input-error').textContent='';
  result=analyze($('draft').value,state,remaining);
  $('empty-result').hidden=true;$('result-content').hidden=false;
  const branch=result.decision;
  $('decision-banner').className=`decision-banner ${branch}`;
  $('decision-icon').textContent=branch==='skip'?'✓':branch==='compile'?'≈':'!';
  $('result-tag').textContent={skip:'PASS',compile:'COMPILE',unknown:'ABSTAIN'}[branch];
  if(branch==='skip'){
    $('decision-title').textContent='校验通过，可以继续';
    $('decision-description').textContent='关键字段完整、取值合法，且成本在预算内。动作可交给下游执行器。';
  }else if(branch==='compile'){
    $('decision-title').textContent='选择已恢复，需要规范转写';
    $('decision-description').textContent='已有依据可确定动作。请交给编译器转写，并检查输出与恢复的字段完全一致。';
  }else{
    const [title,description]=REASONS[result.reason]||['暂不放行','请检查输入和干预配置。'];
    $('decision-title').textContent=title;
    $('decision-description').textContent=description;
    if(result.reason==='missing_design_relevant_evidence'){
      const missing=[];if(result.action.arms===null)missing.push('干预身份 arms');if(result.action.n===null)missing.push('重复次数 n');
      $('decision-description').textContent=`缺少有依据的${missing.join('、')}。请在草稿中明确这些选择后重新校验。`;
    }
  }
  $('field-list').replaceChildren();
  for(const [key,label] of [['arms','干预 arms'],['n','重复次数 n'],['target','机制 target（可选）']]){
    const row=document.createElement('div');row.className='field-item';
    const head=document.createElement('div');head.className='field-head';
    const title=document.createElement('span');title.textContent=label;
    const value=document.createElement('b');value.textContent=result.action[key]===null?'未恢复':JSON.stringify(result.action[key]);
    head.append(title,value);row.append(head);
    const evidence=document.createElement('small'),sources=result.field_sources[key];
    evidence.textContent=sources.length?sources.map(s=>s.source==='draft'?`原文：“${s.quote}”`:`公开状态：${s.path}`).join('；'):key==='target'?'允许为空，不决定所执行的干预。':'当前输入未恢复该字段的有效依据。';
    row.append(evidence);$('field-list').append(row);
  }
  const cost=costOf(state,result.action);
  $('cost-summary').replaceChildren();
  const costLabel=document.createElement('span');costLabel.textContent='预估实验成本';
  const costValue=document.createElement('strong');costValue.textContent=cost===null?'当前字段无法计算':`${cost} / ${Math.min(Number(state.budget),Number(remaining))} 可用单位`;
  $('cost-summary').append(costLabel,costValue);
  $('json-output').textContent=JSON.stringify(result,null,2);
  $('copy').disabled=branch==='unknown';
  $('result-footnote').textContent=branch==='compile'?'展示的是恢复后的动作。在线体验不调用模型编译器，也不执行实验。':branch==='skip'?'此次仅完成动作校验；实验尚未执行。':'本次动作未放行。校验记录保留具体原因和已恢复字段。';
  showTab('fields');
}
$('run').addEventListener('click',run);
$('draft').addEventListener('input',stale);$('remaining').addEventListener('input',stale);
$('draft').addEventListener('keydown',e=>{if((e.metaKey||e.ctrlKey)&&e.key==='Enter'){e.preventDefault();run();}});
$('example').addEventListener('change',()=>{const example=EXAMPLES[$('example').value];$('draft').value=example.draft;$('remaining').value=example.remaining;stale();if(hasCustomConfig)toast('已载入示例草稿；当前仍使用你的自定义干预配置。');});
for(const id of ['fields','json']){
  $(`${id}-tab`).addEventListener('click',()=>showTab(id));
  $(`${id}-tab`).addEventListener('keydown',e=>{if(['ArrowLeft','ArrowRight','Home','End'].includes(e.key)){e.preventDefault();const target=e.key==='Home'?'fields':e.key==='End'?'json':id==='fields'?'json':'fields';showTab(target);$(`${target}-tab`).focus();}});
}
$('copy').addEventListener('click',async()=>{if(!result||result.decision==='unknown')return;try{await navigator.clipboard.writeText(JSON.stringify(result.action,null,2));toast('动作 JSON 已复制');}catch{toast('无法访问剪贴板，请在 JSON 输出中手动复制。');showTab('json');}});
$('export').addEventListener('click',()=>{if(!result)return;const record={exported_at:new Date().toISOString(),engine:'ActionGuard v2 browser analysis demo',draft:$('draft').value,public_state:state,remaining_budget:$('remaining').value,result};const blob=new Blob([JSON.stringify(record,null,2)],{type:'application/json'});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download='actionguard-validation.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
$('config-open').addEventListener('click',()=>{$('config-json').value=JSON.stringify(state,null,2);$('config-error').textContent='';$('config-dialog').showModal();});
$('config-close').addEventListener('click',()=>$('config-dialog').close());
$('config-reset').addEventListener('click',()=>{$('config-json').value=JSON.stringify(DEFAULT_STATE,null,2);$('config-error').textContent='';});
$('config-form').addEventListener('submit',e=>{e.preventDefault();try{const next=validateState(JSON.parse($('config-json').value));state=structuredClone(next);hasCustomConfig=JSON.stringify(state)!==JSON.stringify(DEFAULT_STATE);renderLibrary();stale();$('config-dialog').close();toast('干预配置已应用');}catch(error){$('config-error').textContent=error instanceof SyntaxError?'JSON 格式有误，请检查引号、逗号与括号。':error.message;}});
renderLibrary();stale();
