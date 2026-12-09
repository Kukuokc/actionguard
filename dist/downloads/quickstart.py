"""Unzip actionguard-python.zip next to this file, then run: python3 quickstart.py."""
import json
from actionguard_software.actionguard_v2 import analyze, compiler_messages, validate_compiled

state = {
    "candidate_mechanisms": [{"id": "H1", "associated_intervention_id": "A01"}],
    "candidate_interventions": [
        {"id": "A01", "name": "优化器替换", "aliases": ["更换优化器"], "one_time_cost": 2},
        {"id": "A02", "name": "学习率调整", "aliases": ["调整学习率"], "one_time_cost": 3}
    ],
    "setup_cost": 2,
    "repeat_cost_per_condition": 1,
    "budget": 40
}
draft = "选择 A01，每组重复 4 次。"
remaining = 40
result = analyze(draft, state, remaining)
print(json.dumps(result, ensure_ascii=False, indent=2))

if result["decision"] == "skip":
    print("校验通过。可将 result['action'] 交给你自己的执行器。")
elif result["decision"] == "compile":
    messages = compiler_messages(draft, state, result)
    print("需要编译。请将以下 messages 传给你选择的模型：")
    print(json.dumps(messages, ensure_ascii=False, indent=2))
    # raw = your_model_call(messages)
    # validated = validate_compiled(raw, result, state, remaining)
    # Only continue if validated.get("status") == "validated".
else:
    print("暂不执行：", result["reason"])

# This example does not call a model or execute an experiment.
