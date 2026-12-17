# 检查并打包插件

开发者可先验证空白技能会阻止发布，再按原版本或递增补丁版本生成 DevClaw 安装包。

## Sub-features

- `package-block` 拒绝含占位内容的节点技能。
- `package-none` 保持版本打包。
- `package-patch` 按默认规则递增补丁版本并核对安装包。

## How to get to it (user POV)

在生成的插件上运行 `package --bump none` 保持版本，或运行 `package` 使用默认的 patch 递增。安装包出现在插件的 `dist/`。

## Driving it with verify.py

**Preconditions**  按[索引](README.md)设置 `V`。脚本从版本 `0.1.0` 的新插件开始，首次打包前保留两个空白技能。

运行 `"$V" package`，检查 `package.json` 记录与同目录的两个 ZIP。

- **拦截**　首次 `package` 必须退出 1，报告 `TODO_PLACEHOLDER`。比较前后摘要，确认没有写包或改版本。
- **保持版本**　运行 `add skills --from skills --agents agents` 导入完整内容，再执行 `package --bump none`。得到 `AutoBizDevOps_doc-review-0.1.0.zip`，返回的 `package.version` 为 null。
- **默认递增**　运行 `package`，确认版本从 `0.1.0` 变为 `0.1.1`，生成同前缀的 `0.1.1.zip`。
- **开包核对**　每次比对 `plugin.scaffold.json`、磁盘和包内 `plugin.json` 的版本。ZIP 应通过完整性检查，根目录为 `AutoBizDevOps_doc-review/`，包含编译流程、起草技能、看板配置与构建清单，排除入口配置、`workflow.json` 和 `.scaffold/`。

## Gotchas

正常 `check` 对技能占位内容可只给警告。打包会拒绝这类内容。默认打包会更新插件目录中的版本，验证只在临时插件上运行。
