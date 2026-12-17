---
name: verify-autobiz-plugin
description: 验证本仓库 AutoBiz 看板插件脚手架 autobiz-plugin 的真实 CLI 行为。适用于回归新建插件、技能导入、节点与模块修改、配置重建、DevClaw 宿主模拟和 ZIP 打包，需要命令记录与落盘证据时使用。
---

# 验证 AutoBiz 插件脚手架

从[功能索引](features/README.md)选择本次变更影响的路径。要为业务项目创建或修改插件时，使用仓库的 [booter 引导技能](../../../booter/SKILL.md)。

## Launch

在仓库根目录运行。需要 Python 3.9+ 标准库，生成的宿主命令在 macOS 和 Linux 上调用 PATH 中的 `python3`。CLI 每条命令运行后退出，无需服务、端口、账号或数据库。

```sh
V=.cursor/skills/verify-autobiz-plugin/scripts/verify.py
"$V" doctor
"$V" all
```

每个场景从独立的空临时目录开始。脚本读取 `booter/examples/minimal/input/`，把两步流程转成向导回答，通过 `python3 booter new` 搭建测试插件。确认生成的 ID 是 `AutoBizDevOps_doc-review`，编译流程包含 `draft → review`，起草技能有完成命令后才继续。可以并行运行。

## Doctor

异常时先运行 `"$V" doctor`。它对当前源码调用 `--version`、`module list --json` 和最小示例的 `lint --json`，检查核心模块与可选模块的默认开关。看到 `READY`、当前仓库的 booter 路径和版本且退出码为 0 才继续。独立自检只读，不产生报告。产品命令 `autobiz-plugin doctor` 会重新生成插件，验证时只对本次临时副本执行。

## Drive

运行 `"$V" all` 覆盖索引中的五个场景，也可单跑 `"$V" new`、`"$V" edit`、`"$V" check`、`"$V" simulate` 或 `"$V" package`。单跑会自动自检并准备数据。每条命令使用独立子进程。向导逐行读取 stdin，提示写在 stderr，stdout 保留给 JSON。新建场景还用 `booter/tools/make_pyz.py -o` 临时构建单文件版。

仅验证本地 CLI 和生成插件的宿主命令。脚本清除会话与看板端点环境变量，设置 `AUTOBIZ_SKIP_KNOWLEDGE_PULL=1` 和 `AUTOBIZ_SKIP_NPM_INSTALL=1`。宿主模拟使用项目自带的 `simulate`，产物由模拟器写入。真实 DevClaw 导入、模型执行、联网拉取知识和上传产物需要单独验证。

## Evidence

使用终端 `Evidence` 行给出的 `dist/verify-autobiz-plugin/` 下的独立目录。先读 `summary.json`，再查对应场景的 JSON 记录。对照 `argv`、`stdin`、`exitCode`、`stdout`、`stderr` 与 `observed` 中回读的磁盘内容。预览及拒写场景另存 `before` 和 `after` 文件摘要，打包场景保留两个 ZIP。

按实际跑过的入口报告结果、异常及证据路径。预期拒绝要同时核对退出码与错误码。缺前置条件、步骤失败或证据缺失时，列出失败的操作和原因。对有写入的操作检查生成文件、持久化状态或包内内容。

## Cleanup

每个场景结束或抛出异常时，脚本自动清理本次临时插件、单文件版及 `simulate --keep` 的工作区，再回读证据。强制中断后如有残留，只清理能从本次记录的 `cwd` 确认归属的 `autobiz-verify-` 临时目录。保留证据目录。

## Helpers

[verify.py](scripts/verify.py) 是唯一入口。运行 `"$V" --help` 查看参数，也可以用 `python3 .cursor/skills/verify-autobiz-plugin/scripts/verify.py all`。不需要安装脚手架或覆盖 `booter/dist/`。
