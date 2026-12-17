#!/usr/bin/env python3
"""在独立目录里通过 AutoBiz CLI 验证插件，保留命令、结果与磁盘证据。"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parents[4]
BOOTER = ROOT / "booter"
EXAMPLE = BOOTER / "examples/minimal/input"
ENTRY = "plugin.scaffold.json"
FLOW = "runtime/config/flow.json"
DRAFT = "skills/autobiz/doc-draft/SKILL.md"
PLUGIN_ID = "AutoBizDevOps_doc-review"
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", AUTOBIZ_SKIP_KNOWLEDGE_PULL="1",
           AUTOBIZ_SKIP_NPM_INSTALL="1")
for key in ("PYTHONPATH", "PLUGIN_WORKSPACE", "PROJECT_DIR", "PROJECT_CODE", "FEATURE_ID",
            "SESSION_ID", "AUTOBIZ_BOARD_ENDPOINT", "AUTOBIZ_BOARD_TOKEN"):
    ENV.pop(key, None)


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def read(path):
    return json.loads(path.read_text("utf-8"))


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8")


def snapshot(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
            for p in sorted(root.rglob("*"))}


class Drive:
    def __init__(self, work, proof=None):
        self.work = work
        self.plugin = work / "plugin"
        self.proof = proof
        self.steps = []
        self.env = dict(ENV, TMPDIR=str(work), TEMP=str(work), TMP=str(work))

    def run(self, *args, stdin="", code=0, issue=None, raw=False, entry=BOOTER):
        argv = [sys.executable, "-B", str(entry), *map(str, args)]
        if not raw:
            argv.append("--json")
        step = {"cwd": str(self.work), "argv": argv, "stdin": stdin, "expectedExit": code}
        self.steps.append(step)
        try:
            result = subprocess.run(argv, input=stdin, encoding="utf-8", capture_output=True,
                                    cwd=self.work, env=self.env, timeout=180)
        except subprocess.TimeoutExpired as exc:
            step.update(exitCode=None, stdout=(exc.stdout or b"").decode("utf-8", "replace"),
                        stderr=(exc.stderr or b"").decode("utf-8", "replace"))
            raise
        step.update(exitCode=result.returncode, stdout=result.stdout, stderr=result.stderr)
        require(result.returncode == code,
                f"{args} 预期退出 {code}，得到 {result.returncode}\n{result.stderr or result.stdout[:800]}")
        if raw:
            return result.stdout.strip()
        payload = json.loads(result.stdout)
        step["stdout"] = payload
        require(payload["ok"] is (code == 0), f"{args} 的 ok 与退出码不一致")
        if issue:
            errors = {i["code"] for i in payload["issues"] if i["level"] == "error"}
            require(errors == {issue}, f"{args} 预期 {issue}，得到 {errors}")
        return payload

    def cli(self, *args, **options):
        return self.run("-C", self.plugin, *args, **options)

    def observe(self, path):
        path = self.plugin / path
        value = read(path) if path.suffix == ".json" else path.read_text("utf-8")
        self.steps[-1].setdefault("observed", {})[str(path.relative_to(self.work))] = value
        return value

    def unchanged(self, *args, **options):
        before = snapshot(self.plugin)
        result = self.cli(*args, **options)
        after = snapshot(self.plugin)
        self.steps[-1].update(before=before, after=after)
        require(before == after and result["written"] == [], f"{args} 意外修改了插件")
        return result

    def doctor(self):
        version = self.run("--version", raw=True)
        modules = self.run("module", "list")
        enabled = {m["id"]: m["enabled"] for m in modules["modules"]}
        expected = {"board": True, "session": True, "knowledge": False, "artifactSync": False}
        require(version.startswith("autobiz-plugin ") and enabled == expected, f"{version} 模块异常 {enabled}")
        lint = self.run("-C", EXAMPLE, "lint")
        require(not modules["written"] and not lint["written"], "只读检查报告了写入")
        print(f"READY  {version}  {BOOTER}  Python {sys.version.split()[0]}")

    def seed(self):
        nodes = read(EXAMPLE / "workflow.json")["nodes"]["biz"]
        answers = {"plugin": read(EXAMPLE / ENTRY)["plugin"], "nodes": [dict(n, stage="biz") for n in nodes]}
        self.run("new", self.plugin, "--yes", "--answers", "-", stdin=json.dumps(answers, ensure_ascii=False))
        require(self.observe(ENTRY)["plugin"]["id"] == PLUGIN_ID, "插件 ID 前缀异常")
        require([n["id"] for n in self.observe(FLOW)["nodes"]] == ["draft", "review"], "示例流程不符")
        require("--checkpoint draft_done" in self.observe(DRAFT), "缺少起草完成命令")
        return answers

    def new(self, answers):
        guided = self.work / "guided"
        lines = ["1", "doc-review", "Doc-Review-Kanban", "", "文档起草与评审",
                 "draft", "起草", "biz", "", "doc-draft", "DRAFT.md", "Y",
                 "review", "评审", "biz", "", "doc-review", "REVIEW.md", "N",
                 "", "", "", "N", "N", "N"]
        self.run("new", guided, stdin="\n".join(lines) + "\n")
        require(self.observe(guided / FLOW) == read(self.plugin / FLOW), "向导与回答文件的流程不同")
        for name, flags, reply in [("manual", ["--manual"], ""), ("choice", [], "2\n")]:
            target = self.work / name
            self.run("new", target, *flags, stdin=reply)
            refs = self.observe(target / ENTRY)["modules"]
            module_files = {p.stem for p in (target / "modules").glob("*.json") if p.is_file()}
            self.steps[-1]["moduleFiles"] = sorted(module_files)
            require(set(refs) == {"board", "session", "knowledge"} and
                    module_files == set(refs) | {"artifactSync"}, "自行配置的模块文件或启用状态错误")
            require("name: my-skill" in self.observe(target / "skills/my-skill/SKILL.md")
                    and not (target / "plugin.json").exists(), "自行配置应停在空白技能")
        skeleton = self.work / "skeleton"
        self.run("new", skeleton, "--skeleton", "--module", "board")
        require(self.observe(skeleton / ENTRY)["modules"] == {"board": "./modules/board.json"}
                and not (skeleton / "skills").exists(), "配置骨架内容错误")
        self.run("-C", skeleton, "lint", code=1, issue="TODO_FIELD")
        pyz = self.work / "autobiz-plugin.pyz"
        self.run("-o", pyz, entry=BOOTER / "tools/make_pyz.py", raw=True)
        save(self.work / "answers.json", answers)
        packaged = self.work / "packaged"
        self.run("new", packaged, "--yes", "--answers", "answers.json", entry=pyz)
        require(self.observe(packaged / FLOW) == read(self.plugin / FLOW), "单文件版与源码版流程不同")

    def import_skills(self, single=False):
        collection = self.work / "skills"
        for name, action, output in [("doc-draft", "起草", "DRAFT.md"), ("doc-review", "评审", "REVIEW.md")]:
            source = (self.work if single and name == "doc-draft" else collection) / name
            source.mkdir(parents=True)
            text = f"---\nname: {name}\ndescription: {action}文档时使用\n---\n\n将{action}结果写入 {output}。\n"
            (source / "SKILL.md").write_text(text, "utf-8")
        if single:
            self.cli("add", "skill", "doc-draft", "--from", "doc-draft")
            require("起草结果写入 DRAFT.md" in self.observe(DRAFT), "单个技能正文未导入")
        agents = self.work / "agents"
        agents.mkdir()
        (agents / "critic.md").write_text("检查文档中的遗漏。", "utf-8")
        added = self.cli("add", "skills", "--from", "skills", "--agents", "agents")
        expected = ["doc-review"] if single else ["doc-draft", "doc-review"]
        require(added["importedSkills"] == expected and self.observe("agents/critic.md") == "检查文档中的遗漏。",
                "批量导入结果不符")
        review = self.observe("skills/autobiz/doc-review/SKILL.md")
        require("评审结果写入 REVIEW.md" in review and "--checkpoint review_done" in review, "评审技能内容异常")

    def edit(self):
        self.import_skills(single=True)
        self.unchanged("add", "skill", "doc-draft", "--from", "doc-draft", code=2, issue="USAGE")
        self.cli("add", "node", "publish", "--name", "发布", "--skill", "doc-publish",
                 "--stage", "ops", "--seq", "3", "--output", "RELEASE.md")
        require(self.observe("workflow.json")["nodes"]["ops"][0]["id"] == "publish"
                and self.observe(FLOW)["nodes"][-1]["skillDir"] == "skills/autoops/doc-publish"
                and "--checkpoint publish_done" in self.observe("skills/autoops/doc-publish/SKILL.md"),
                "发布节点、编译流程或技能未同步更新")
        self.cli("module", "enable", "artifactSync", "--set", "allowedFrom=review:done")
        config = self.observe("modules/artifactSync.json")
        require(config["allowedFrom"] == "review:done" and "RELEASE.md" in config["artifacts"], "同步配置缺失")
        for enabled in (True, False):
            if not enabled:
                self.cli("module", "disable", "artifactSync")
            modules = self.cli("module", "list")["modules"]
            sync = next(m for m in modules if m["id"] == "artifactSync")
            require(sync["enabled"] is enabled
                    and ("artifactSync" in self.observe(ENTRY).get("modules", {})) == enabled
                    and self.observe("board_core/modules.json")["modules"]["artifactSync"]["enabled"] is enabled
                    and self.observe("modules/artifactSync.json") == config, "产物同步开关与磁盘状态不一致")

    def check(self):
        self.import_skills()
        skill = self.plugin / DRAFT
        updated = "起草项目提案时使用"
        skill.write_text(self.observe(DRAFT).replace("起草文档时使用", updated), "utf-8")
        stale = self.unchanged("lint", code=1, issue="BUILD_STALE")
        self.observe(DRAFT)
        require(any(i["file"] == DRAFT for i in stale["issues"]), "过期诊断没有指向起草技能")
        blocked = self.cli("check", code=1, issue="BUILD_STALE")
        require(blocked["contract"]["ran"] is False, "过期构建不应进入契约测试")
        # changes.inputs 只列核心配置。技能描述的摘要由 lint 单独验证。
        workflow = read(self.plugin / "workflow.json")
        workflow["nodes"]["biz"][1]["name"] = "复核"
        save(self.plugin / "workflow.json", workflow)
        preview = self.unchanged("doctor", "--dry-run")
        self.observe("workflow.json")
        require("workflow.json" in preview["changes"]["inputs"], "预览未识别流程修改")
        self.cli("doctor")
        require(self.observe(FLOW)["nodes"][1]["name"] == "复核", "新节点名未写入编译流程")
        board = self.observe("runtime/config/board.json")
        require(board["nodes"]["biz"][0]["description"] == updated, "新描述未写入看板")
        self.cli("lint")
        contract = self.cli("check", "--strict")["contract"]
        require(contract["ran"] and contract["steps"] and all(s["ok"] for s in contract["steps"]), "契约未通过")

    def simulate(self):
        for partial in (True, False):
            flags = ["--to", "draft_done"] if partial else []
            sim = self.cli("simulate", "--feature", "proof", "--keep", *flags)["simulation"]
            require(sim["ran"] and not sim["stale"] and sim["steps"] and all(s["ok"] for s in sim["steps"]),
                    "宿主流程没有在最新生成结果上通过")
            expected = [("draft", "done"), ("review", "not_started" if partial else "done")]
            require([(n["id"], n["status"]) for n in sim["nodes"]] == expected
                    and sim["stoppedAt"] == ("draft_done" if partial else None), "节点推进结果错误")
            workspace = Path(sim["workspace"]).resolve()
            require(workspace.parent == self.work, "模拟目录没有隔离在本次运行中")
            meta = workspace / "ws/demo-project/.autobizdevops"
            state = self.observe(meta / "state.json")["features"]["proof"]
            require(state["checkpoint"] == ("draft_done" if partial else "review_done"), "持久化检查点不符")
            files = meta / "features/proof"
            self.steps[-1]["artifacts"] = snapshot(files)
            require(self.observe(files / "DRAFT.md").strip(), "起草产物为空")
            review = files / "REVIEW.md"
            require(not review.exists() if partial else self.observe(review).strip(), "评审产物与进度不符")

    def package(self):
        self.unchanged("package", code=1, issue="TODO_PLACEHOLDER")
        self.import_skills()
        for version, flags in [("0.1.0", ["--bump", "none"]), ("0.1.1", [])]:
            package = self.cli("package", *flags)["package"]
            rel = f"dist/{PLUGIN_ID}-{version}.zip"
            change = None if flags else {"from": "0.1.0", "to": version}
            require(package["path"] == rel and package["version"] == change, "打包路径或版本变化不符")
            require(self.observe(ENTRY)["plugin"]["version"] == self.observe("plugin.json")["version"] == version,
                    "插件版本未同步")
            archive = self.plugin / rel
            saved = self.proof / archive.name
            shutil.copyfile(archive, saved)
            with zipfile.ZipFile(saved) as z:
                prefix = PLUGIN_ID + "/"
                names = z.namelist()
                require(z.testzip() is None and all(n.startswith(prefix) for n in names), "ZIP 损坏或根目录错误")
                require(json.loads(z.read(prefix + "plugin.json"))["version"] == version, "包内版本错误")
                files = {n[len(prefix):] for n in names}
                require({FLOW, DRAFT, "runtime/build-manifest.json", "board_core/board_config.json"} <= files
                        and not {ENTRY, "workflow.json"} & files and not any(f.startswith(".scaffold/") for f in files),
                        "ZIP 中运行文件缺失或包含开发配置")


FEATURES = ("new", "edit", "check", "simulate", "package")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("feature", choices=("doctor", *FEATURES, "all"))
    feature = parser.parse_args().feature
    require(sys.version_info >= (3, 9), "需要 Python 3.9+")
    if feature == "doctor":
        Drive(BOOTER).doctor()
        return 0

    base = ROOT / "dist/verify-autobiz-plugin"
    base.mkdir(parents=True, exist_ok=True)
    proof = Path(tempfile.mkdtemp(dir=base))
    print(f"Evidence  {proof}", flush=True)
    results = {}
    for name in FEATURES if feature == "all" else (feature,):
        with tempfile.TemporaryDirectory(prefix="autobiz-verify-") as tmp:
            drive = Drive(Path(tmp).resolve(), proof)
            try:
                drive.doctor()
                answers = drive.seed()
                if name == "new":
                    drive.new(answers)
                else:
                    getattr(drive, name)()
                results[name] = "PASS"
            except Exception as exc:
                results[name] = f"FAIL  {type(exc).__name__}  {exc}"
            finally:
                save(proof / f"{name}.json", drive.steps)
        require(not drive.work.exists() and read(proof / f"{name}.json"), "清理失败或证据丢失")
        print(f"{name}  {results[name]}", flush=True)
        save(proof / "summary.json", results)
    return int(any(status != "PASS" for status in results.values()))


if __name__ == "__main__":
    sys.exit(main())
