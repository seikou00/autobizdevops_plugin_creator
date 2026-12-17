# 检查并重新生成插件

开发者修改技能描述或流程后，可以识别过期构建、预览改动、重新生成，再让契约测试检查新插件。

## Sub-features

- `check-stale` 检测技能描述变化，阻止在过期结果上执行契约测试。
- `check-preview` 预览流程改动并验证没有写入。
- `check-rebuild` 重新生成看板与流程，执行严格检查。

## How to get to it (user POV)

在插件上运行 `lint` 或 `check` 查问题，用 `doctor --dry-run` 预览，用 `doctor` 写入。运行 `check --strict` 可把警告也视作失败。

## Driving it with verify.py

**Preconditions**  按[索引](README.md)设置 `V`。脚本已通过 `add skills` 导入两个有正文的技能。

运行 `"$V" check`，在 `check.json` 中对照以下动作。

- **使构建过期**　只把起草技能描述改为「起草项目提案时使用」。`lint` 与 `check` 均应退出 1 并报告 `BUILD_STALE`。前者定位起草技能，后者的 `contract.ran` 为 false。
- **预览**　再将 `workflow.json` 的第二个节点显示名改为「复核」。`doctor --dry-run` 应在 `changes.inputs` 中列出 `workflow.json`，`written` 为空，插件目录树与文件摘要前后一致。
- **应用**　执行 `doctor`，回读 `runtime/config/flow.json` 中的新显示名和 `runtime/config/board.json` 中的新描述。
- **复查**　`lint` 和 `check --strict` 均退出 0。确认 `contract.ran` 为 true，步骤非空且全部通过。

## Gotchas

`changes.inputs` 列出改动的核心配置。技能描述的过期诊断看 `lint`，重建结果看看板配置。直接修改编译产物会引入漂移，无法复现这个场景。
