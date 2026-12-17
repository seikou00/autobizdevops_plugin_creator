# AutoBiz CLI 验证索引

先按改动选路径，跨场景改动运行 `"$V" all`。以下命令均从仓库根目录执行。

```sh
V=.cursor/skills/verify-autobiz-plugin/scripts/verify.py
"$V" doctor
```

| 用户操作 | 执行命令 | 主要证据 |
|---|---|---|
| [新建插件](new.md) | `"$V" new` | 向导回答、配置骨架、源码与单文件版的流程 |
| [导入技能，调整节点和模块](edit.md) | `"$V" edit` | 技能与 agents、发布节点、同步开关 |
| [检查和重新生成](check.md) | `"$V" check` | 过期诊断、预览前后摘要、看板和契约 |
| [模拟宿主](simulate.md) | `"$V" simulate` | 两次独立运行的检查点、节点状态和产物 |
| [生成安装包](package.md) | `"$V" package` | 拒绝占位技能、版本和 ZIP 内容 |

## 共同起点

- [验证脚本](../scripts/verify.py) 在每个场景单独建插件。用例源自 `booter/examples/minimal/input/`，版本为 `0.1.0`，两个 Biz 节点分别输出 `DRAFT.md` 与 `REVIEW.md`。如示例不再满足这些条件，记录阻塞点。
- 下文以 `plugin` 表示该次临时插件目录。文中的 CLI 子命令展示脚本执行的动作。实际路径、`-C`、`--json`、输入和输出在同名 JSON 中可查。无需在自己的插件上重放。
- 初始 `SKILL_MISSING` 警告来自尚未导入技能的示例。`new` 会生成空白技能，`check` 和 `package` 场景会在需要时通过 CLI 导入含描述和正文的技能。

## 验收与维护

按条目核对各入口，指出未覆盖的入口。CLI 成功为 0，校验错误为 1，用法错误为 2。脚本只有在预期结果与磁盘状态都符合时才报 `PASS`。失败时查看最后一条命令和 `stdout.issues`，重跑只读自检后再复现。功能变更时同步更新索引、对应条目和验证脚本。
