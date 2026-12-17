# 导入技能、增加节点和开关模块

开发者可替换空白技能、带入 agents、增加发布节点，并控制产物同步是否出现在看板上。

## Sub-features

- `edit-skill` 导入单个技能，拒绝重复覆盖。
- `edit-collection` 批量导入技能与 agents。
- `edit-node` 增加发布节点并生成对应技能。
- `edit-sync` 启用和禁用产物同步，保留本地配置。

## How to get to it (user POV)

在已生成的插件目录用 `add skill`、`add skills`、`add node` 修改资源与流程，用 `module enable`、`module disable` 切换模块，用 `module list` 查看状态。

## Driving it with verify.py

**Preconditions**  按[索引](README.md)设置 `V`。脚本创建带空白技能的插件，并在插件外准备起草技能、评审技能集合和 `agents/critic.md`。

运行 `"$V" edit`，按顺序查看 `edit.json`。

- **单个导入**　`add skill doc-draft --from doc-draft` 后，从 `skills/autobiz/doc-draft/SKILL.md` 读回起草正文。
- **批量导入**　`add skills --from skills --agents agents` 返回的 `importedSkills` 含 `doc-review`。核对评审正文、`review_done` 命令和 agent 文件内容。
- **拒绝覆盖**　重复第一次导入。预期退出 2，错误码 `USAGE`，插件文件摘要保持不变。
- **增加节点**　`add node publish --name 发布 --skill doc-publish --stage ops --seq 3 --output RELEASE.md` 后核对 workflow、编译流程和 `skills/autoops/doc-publish/SKILL.md` 的 `publish_done`。
- **切换模块**　运行 `module enable artifactSync --set allowedFrom=review:done`，再运行 `module disable artifactSync`。每次都用 `module list` 和 `board_core/modules.json` 交叉核对。关闭后 `modules/artifactSync.json` 中仍保留 `RELEASE.md` 和原同步起点。

## Gotchas

`--from` 和 `--agents` 的相对路径以 CLI 工作目录为准，`-C` 只指定目标插件。初次启用会预填待补充的产物简述。验证开关不会发起上传。
