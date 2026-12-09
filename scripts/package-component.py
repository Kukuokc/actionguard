"""Package the unchanged Python validator with a product-oriented quick start."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parents[1]
readme = '''ActionGuard Python 组件

用途
在科研 Agent 草稿生成之后，检查单干预动作的干预身份、重复次数和预算，返回字段来源。

快速开始
1. 解压本 ZIP。
2. 安装 Python 3.8 或更高版本。
3. 在解压目录运行：python3 quickstart.py
核心组件只使用 Python 标准库，不需要 API Key，也不会执行实验。

接入自己的工作流
from actionguard_software.actionguard_v2 import analyze
result = analyze(draft, state, remaining)

state 的必要字段见 quickstart.py：
candidate_interventions：候选干预列表，包含 id、one_time_cost，可选 name、aliases。
candidate_mechanisms：候选机制列表，包含 id，可选 associated_intervention_id。
setup_cost：固定实验成本。
repeat_cost_per_condition：每个条件每次重复的成本。
budget：单步实验预算上限。
remaining：本次调用传入的当前剩余预算。

结果分支
skip：满足现有校验条件，action 可交给自己的执行器。
compile：需要模型规范转写。用 compiler_messages() 生成请求，模型返回后用 validate_compiled() 复核。
unknown：依据缺失、冲突、取值非法或超预算，查看 reason。

边界
当前契约为单干预，n 为 2–10 的整数。自然语言匹配是确定性规则，支持列明的 ID、精确别名和次数表达。
该组件不提供模型服务，不执行实验。它检查已有选择，不规划或补全缺失的科学选择。
保留原 ActionGuard v2 校验源码；本次仅新增组件封装、使用说明与接入示例。
'''
with ZipFile(root/'dist/downloads/actionguard-python.zip','w',ZIP_DEFLATED) as z:
    z.write(root/'reference/actionguard_v2.py','actionguard_software/actionguard_v2.py')
    z.writestr('actionguard_software/__init__.py','"""ActionGuard source-bound action validation."""\n')
    z.write(root/'dist/downloads/quickstart.py','quickstart.py')
    z.writestr('README.txt',readme)
print('Created product component ZIP with unchanged ActionGuard v2 core.')
