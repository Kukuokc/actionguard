# ActionGuard 网站使用指南

## 访问网站：直接打开链接

官网地址：**https://kukuokc.github.io/actionguard/**

电脑、手机和平板都可以在浏览器中打开。你和其他访客都不需要登录 GitHub 或 ChatGPT，也不用安装软件。建议收藏这个网址；给别人展示时，分享这个网址即可。

网站目前提供产品介绍、浏览器内的动作校验体验，以及 Codex 插件和 Python 组件下载。网站没有单独的用户账号、登录后台或云端历史记录。校验输入只在当前页面内使用，刷新或关闭页面后不会自动保存。

## 管理网站：登录 GitHub

网站的文件保存在你的 **Kukuokc/actionguard** 仓库：

https://github.com/Kukuokc/actionguard

修改网站时，登录 GitHub 的 **Kukuokc** 账号。这个账号控制仓库和网站发布。官网上的普通访客看不到管理权限。

进入仓库后，可以在 **Settings → Pages** 查看发布地址、发布来源，以及以后要配置的自有域名。当前来源为 **Deploy from a branch → codex/website → /(root)**。

网站文案在 `dist/index.html`，颜色与布局在 `dist/styles.css`，图片在 `dist/assets/`，交互逻辑在 `dist/app.mjs` 和 `dist/guard.mjs`。官网源文件与插件源文件保存在 `main` 分支；发布分支 `codex/website` 中只放可访问的网页文件。

后续修改文案、图片或功能，可以让开发者在仓库中修改并发布。只改 `main` 的源文件不会自动同步这套分支发布方式；发布命令是：

```bash
git subtree push --prefix dist origin codex/website
```

发布需要一点时间。新版本完成后，刷新官网即可看到；若浏览器还缓存旧图，可用强制刷新（Mac：Command+Shift+R；Windows：Ctrl+F5）。

## 服务器已经由 GitHub 提供

| 部分 | 在当前项目中的作用 |
|---|---|
| GitHub 仓库 | 保存网站、Logo、插件代码及其修改记录 |
| GitHub Pages | 在 GitHub 的服务器上托管公开网页 |
| `kukuokc.github.io/actionguard/` | GitHub 提供的公开访问地址 |
| 访客的浏览器 | 显示页面，运行当前的动作校验演示 |

你不需要租云服务器、购买 GPU、一直开着自己的电脑或启动本地终端。GitHub Pages 为当前的公开仓库提供托管；现有网址也由 GitHub 提供，所以目前这套网站不用额外购买服务器或域名。GitHub 的服务有使用限制，后续访问量或用途显著变化时再评估即可。

网站是否可访问取决于 GitHub Pages 服务及访客的网络。关闭自己的电脑不会关闭官网。若删除仓库、停用 Pages 或更改网址结构，则会影响访问。

## 官网、Codex 插件与模型服务是三个部分

**官网**是入口：介绍 ActionGuard、提供演示和下载。

**网页演示**运行的是浏览器版的确定性规则检查；不调用大模型，也不自动执行真实实验。因此它不需要你的模型 API Key 或后台计算服务器。

**Codex 版插件**在使用者自己的 Codex 环境中运行 Python 校验脚本。安装它不要求连接新的账号或另配模型 API Key；使用 Codex 本身仍遵循使用者已有的账号和用量方案。插件不会把 Codex 的模型能力部署到这个网站上。

## 什么时候需要后端

以下功能如果以后要做，需要新增后端服务，而不是仅靠当前的 GitHub Pages：

- 在网页中注册账号、登录，并跨设备保存个人历史。
- 网页直接调用模型，且由产品方统一管理密钥、用量或计费。
- 在云端运行 Python、长时间实验任务或数据库。

后端可以使用托管平台或无服务器函数，不一定要购买和管理一整台云服务器。模型密钥应保存在后端，不放进公开仓库或浏览器代码。自有域名只是更换访问地址，不会自动提供这些后台功能。

当前阶段，产品展示、规则体验、插件下载用现有方案即可。

## 关于之前的 ChatGPT 登录提示

早期的 `chatgpt.site` 链接是仅拥有者可见的预览，平台会要求 ChatGPT 登录。它不是官网的管理账号，也不是 ActionGuard 的使用要求。

对外访问与分享统一使用 **https://kukuokc.github.io/actionguard/**。这个 GitHub Pages 地址公开可访问，无需 ChatGPT 登录。
