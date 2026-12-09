<p align="center"><img src="branding/actionguard-logo.png" width="220" alt="ActionGuard"></p>
<h1 align="center">ActionGuard</h1>
<p align="center">给 Agent 的下一步，加一道校验。</p>

ActionGuard 检查科研 Agent 草稿中的干预、重复次数、字段依据与预算，并将结果交回工作流。当前提供 **Codex 本地 Skill、可分发插件包、Python 核心和产品网站**。

## 安装到 Codex

需要 Python 3.8 或更高版本。核心运行不需要第三方 Python 包、模型 API Key 或账号连接。

```bash
git clone https://github.com/Kukuokc/actionguard.git
cd actionguard
python3 plugins/actionguard/install_codex.py
```

也可以从官网的“下载 Codex 版”取得 ZIP，完整解压后运行其中的 `python3 install_codex.py`。

安装脚本把 Skill 复制到 `~/.agents/skills/actionguard`，不修改 Codex 模型、登录、MCP、hooks 或权限设置。已有不同版本时会停止；使用 `--replace` 才会先备份再替换。

在 Codex 新对话中调用：

```text
$actionguard
请用我提供的干预配置检查这段草稿：选择 A01，每组重复 4 次。
剩余预算为 40。返回校验结论和字段依据。
```

如果新 Skill 没有出现，重启 Codex。需要先有真实的干预库和成本配置；示例配置仅用于演示。

## 直接运行本地示例

```bash
python3 plugins/actionguard/skills/actionguard/scripts/actionguard.py check \
  --request plugins/actionguard/skills/actionguard/references/example-request.json
```

| 结果 | 含义 | CLI 返回码 |
|---|---|---:|
| `skip` | 字段完整、合法且预算足够，可交给执行器 | 0 |
| `compile` | 已恢复选择，需要规范转写并复核 | 10 |
| `unknown` | 缺失、冲突、非法或超预算，暂不放行 | 20 |
| 输入错误 | 请求或公开配置格式不正确 | 2 |

编译结果验证会重新分析原始请求，不接受被修改过的字段作为已通过凭证：

```bash
python3 plugins/actionguard/skills/actionguard/scripts/actionguard.py validate \
  --request request.json --compiled compiled.json
```

## 如何适配模型

核心输入为 `draft + state + remaining`，输出为 `decision + action + field_sources`。校验代码本身不调用模型。

```text
模型生成草稿 → ActionGuard 本地校验
                     ├─ skip：交给执行器
                     ├─ compile：模型转写 → validate_compiled → 执行器
                     └─ unknown：返回原因，补充依据
```

Codex 版通过 Skill 调用同一份 Python 核心；规范转写由当前 Codex 模型完成。其他模型可通过工具调用或 Python 接口连接这一契约。Claude、Gemini、Qwen 等平台还没有经过本仓库的端到端验证，不应把模型无关的核心误认为已完成所有平台的原生插件适配。

当前检查范围是单干预实验：`arms` 只有一个干预，`n` 为 2–10 的整数。自然语言恢复使用确定性规则。它不是通用命令安全审计器，也不会自动拦截 Codex 的全部工具调用。需要强制把关的应用，应在执行器入口要求校验成功。

网站的访问、管理、托管与费用说明见 [网站使用指南](docs/website-guide.md)。

## 运行产品网站

```bash
python3 -m http.server 8765 --directory dist
```

浏览器打开 `http://localhost:8765`。网页演示在浏览器运行，不上传草稿、不调用模型、不执行实验。网站为静态文件，不需要构建。

官网使用 GitHub Pages 的 `codex/website` 分支。公开网址为 https://kukuokc.github.io/actionguard/ ，不要求使用 ChatGPT 登录。

修改 `dist/` 并提交到 `main` 后，运行 `git subtree push --prefix dist origin codex/website` 更新网页；GitHub Pages 从该分支的根目录发布。

## 校验与目录

```bash
python3 -B scripts/test_codex_adapter.py
node scripts/check-parity.mjs
```

- `plugins/actionguard/`：标准插件包，含 `plugin.json`、Skill 和安装脚本。
- `dist/`：产品官网与浏览器演示。
- `reference/actionguard_v2.py`：原始校验核心，用于对照。
- `scripts/`：打包与行为检查。
- `branding/`：手写 ag 小熊 Logo 与设计说明。

Codex 适配器测试覆盖放行、转写、字段篡改、预算变化、冲突、非法配置、重复 JSON 键和安装保护；浏览器检查包含 176 个与 Python 核心的对照用例。测试不等同于任意自然语言上的正确性保证。

## 分发状态

当前是 `0.1.0` 本地发行版，尚未提交公共插件商店。插件目录使用 [Agent Plugins](https://developers.openai.com/plugins/build/plugins) 的根清单结构，Skill 安装路径参考 [Codex Skills](https://developers.openai.com/codex/skills)。许可证由项目作者另行确定，本仓库暂未声明开源许可证。
