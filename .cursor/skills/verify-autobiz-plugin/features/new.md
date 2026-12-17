# 新建插件

开发者可以用向导或回答文件直接生成两步插件，也可以先取得待填写的配置骨架。

## Sub-features

- `new-guided` 通过全引导对话生成起草和评审节点。
- `new-answers` 从标准输入或回答文件非交互创建插件。
- `new-manual` 生成全部模块配置及一个空白技能。
- `new-skeleton` 仅生成指定模块和核心配置。

## How to get to it (user POV)

运行 `new` 后选择「1 全引导对话」或「2 自行配置」。脚本调用可用 `--yes --answers`、`--manual` 或 `--skeleton --module board`。

## Driving it with verify.py

**Preconditions**  按[索引](README.md)设置 `V`。各目标目录尚未创建，能从源码构建单文件版。

运行 `"$V" new`，检查 `new.json` 中各次调用。

- **向导**　`new guided` 选择 1，填写 `doc-review` 和两个 Biz 节点，保留空白技能。核对 stderr 问题、stdin 答案和 `runtime/config/flow.json` 中的节点顺序。
- **回答**　源码运行 `new plugin --yes --answers -`，新打出的 pyz 运行 `new packaged --yes --answers answers.json`。检查 ID 前缀、`draft_done` 技能命令，比较两种回答方式与向导生成的流程。
- **自行配置**　分别运行 `new choice` 输入 2 和 `new manual --manual`。两者都应有 `skills/my-skill/SKILL.md`、四份模块配置，入口仅引用 board、session、knowledge，尚未生成 `plugin.json`。
- **配置骨架**　`new skeleton --skeleton --module board` 后入口只引用 board，没有技能目录。再跑 `-C skeleton lint` 应退出 1 并定位 `TODO_FIELD`。

## Gotchas

向导把提问写入 stderr。空行接受默认值，不能删掉。回答文件的 nodes 为含 stage 的列表，直接传入按阶段分组的 workflow 会失败。
