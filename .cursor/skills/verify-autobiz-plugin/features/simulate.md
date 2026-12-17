# 模拟 DevClaw 推进流程

开发者在本机调用生成的宿主命令，可在起草完成时停下检查，也可走完评审，确认状态与产物同步变化。

## Sub-features

- `simulate-stop` 在指定检查点停止。
- `simulate-full` 从新工作区完成全部节点。
- `simulate-state` 比较宿主返回的节点状态与实际保存的检查点和产物。

## How to get to it (user POV)

在生成的插件上运行 `simulate`。用 `--feature proof` 指定工作项，`--to draft_done` 限定终点，`--keep` 留下工作区供脚本检查。

## Driving it with verify.py

**Preconditions**  按[索引](README.md)设置 `V`。插件包含 `draft_done` 和 `review_done` 检查点，当前平台的解释器可用。

运行 `"$V" simulate`，在 `simulate.json` 核对两次调用。两次都应有 `simulation.ran=true`、`stale=false` 和全部成功的步骤。

- **中途停止**　`simulate --feature proof --keep --to draft_done` 返回 `stoppedAt=draft_done`。起草为 `done`，评审为 `not_started`，仅有非空的 `DRAFT.md`。
- **完整运行**　`simulate --feature proof --keep` 返回两个 `done`，`stoppedAt` 为 null。`DRAFT.md` 与 `REVIEW.md` 均非空。
- **核对落盘状态**　每次都查看返回工作区下 `ws/demo-project/.autobizdevops/state.json` 的 `features.proof.checkpoint`，分别为 `draft_done` 和 `review_done`。产物位于同级 `features/proof/`。

## Gotchas

两次调用各自创建工作区。若 `stale=true`，模拟会沿用上次构建，即使退出 0 也无法证明当前改动生效。模拟器自动写示例产物，只能证明宿主契约和状态推进。
