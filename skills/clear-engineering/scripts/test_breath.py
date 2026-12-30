"""Exercise the public breath command against fictional ledgers in a temporary project."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch


SCRIPTS = Path(__file__).resolve().parent


def invoke(root, script, *args):
    return subprocess.run(
        [sys.executable, "-B", "-X", "utf8", str(SCRIPTS / script), *args],
        cwd=root, capture_output=True, encoding="utf-8", timeout=15,
    )


def recall(root, query, *args, expect_issue=False):
    result = invoke(root, "breath.py", "--query", query, *args)
    assert result.stdout.strip(), (result.returncode, result.stderr)
    data = json.loads(result.stdout)
    assert bool(data["issues"]) == expect_issue, data
    assert (result.returncode != 0) == expect_issue, (data, result.stderr)
    return data["matches"]


def check_hook(root, ledger, paragraph):
    # Model-free race check: an editor withdraws a tag while search is running.
    from argparse import Namespace
    import breath
    from types import SimpleNamespace

    args = Namespace(source=[], index=[], ombre_src=root, endpoint=root / "local.json", cache_dir=root, worker=None)
    (root / "ledger_breath.py").touch()
    args.endpoint.write_text("{}", encoding="utf-8")
    event = dict(hook_event_name="UserPromptSubmit", cwd=str(root), prompt="current question")
    assert breath.hook_query(event, root) == (event["prompt"], True)
    assert breath.hook_query(dict(event, cwd=str(root.parent)), root) == (event["prompt"], False)
    assert breath.hook_query(dict(event, hook_event_name="Stop"), root) == ("", False)
    assert breath.hook_query(dict(event, prompt="继续。"), root) == ("", False)
    assert breath.hook_query(dict(event, prompt="继续用原来的数据库？"), root) == ("继续用原来的数据库？", True)
    original = ledger.read_text(encoding="utf-8")

    async def search(project, records, query, endpoint, cache):
        match, = [r for r in records if r["text"] == paragraph]
        ledger.write_text(original.replace(paragraph, paragraph.replace("#方向变更", "")), encoding="utf-8")
        return [match]

    with patch.dict(sys.modules, ledger_breath=SimpleNamespace(recall=search)):
        assert breath.ombre_recall(args, root, event["prompt"]) == []
    ledger.write_text(original, encoding="utf-8")

    (root / "ledger_worker.py").touch()
    args.worker = root / "worker.json"

    def client(descriptor, project, records, query):
        assert descriptor == args.worker and project == root and query == event["prompt"]
        return [r for r in records if r["text"] == paragraph]

    with patch.dict(sys.modules, ledger_worker=SimpleNamespace(client_recall=client)):
        hit, = breath.ombre_recall(args, root, event["prompt"])
        assert hit["text"] == paragraph
        event["prompt"] = "请开新窗口测试一下自动召回"
        assert not breath.ombre_recall(args, root, event["prompt"])
        event["prompt"] = "测试一下自动召回，馆际借展的天文底片怎么运输？"
        assert breath.ombre_recall(args, root, event["prompt"]) == [hit]

    # A separate Skill and worker installation need not share a parent.
    (root / "ledger_worker.py").write_text(
        "def client_recall(descriptor, project, records, query):\n"
        "    return records[:1]\n", encoding="utf-8")
    handoff = ["--handoff", "馆际借展的天文底片怎么运输？", "--worker", str(args.worker)]
    assert invoke(root, "breath.py", *handoff).returncode == 2
    handoff.extend(["--ombre-src", str(root)])
    for project in (root.parent, root):
        args.worker.write_text(json.dumps({"project": str(project)}), encoding="utf-8")
        result = invoke(root, "breath.py", *handoff)
        data = json.loads(result.stdout)
        if project != root:
            assert result.returncode == 1 and data["status"] == "unavailable" and not data["matches"]
        else:
            assert result.returncode == 0 and data["matches"][0]["text"] == paragraph


def check_experience(root, ledger):
    # A paired installation and a project with two explicitly listed sources.
    import shutil
    agents = root / "AGENTS.md"
    manifest = root / ".ce-breath-sources"
    note = '- <a id="lens"></a>**镜片结露。** #工程经验 #镜片17 温度稳定后再开盖。'
    agents.write_text(note + "\n\n示例 `#工程经验`\n\n#工程经验草案\n", encoding="utf-8")
    # The only default experience before registration is the bundled method.
    method, = recall(root, "#工程经验")
    bundled = SCRIPTS.parent / "SKILL.zh-CN.md"
    assert Path(method["file"]) == bundled and "候选做法" in method["text"]
    assert method["text"] == bundled.read_text(encoding="utf-8").splitlines()[method["line"] - 1]
    manifest.write_text(ledger.name + "\nAGENTS.md\n", encoding="utf-8")
    assert [r["text"] for r in recall(root, "#工程经验")] == [note, method["text"]]
    assert recall(root, "镜片 17")[0]["text"] == note
    assert not recall(root, "#工程经验", "--source", ledger.name)
    assert not recall(root, "#工程经验 馆际借展的天文底片还放蓝框运输吗？")

    home = root / "paired"
    scripts = home / "scripts"
    adapter = home / "ombre" / "src"
    worker = home / "run" / "worker.json"
    for path in (scripts, adapter, worker.parent):
        path.mkdir(parents=True)
    for name in ("breath.py", "build_navigation.py"):
        shutil.copyfile(SCRIPTS / name, scripts / name)
    worker.write_text(json.dumps({"project": str(root)}), encoding="utf-8")
    (adapter / "ledger_worker.py").write_text(
        "def client_recall(descriptor, project, records, query):\n"
        "    assert query == '开盖前要注意什么？'\n"
        "    assert {r['file'] for r in records} == {'AGENTS.md', 'decisions.md'}\n"
        "    return records\n", encoding="utf-8")

    def call(*args, prompt=None, code=0, cwd=root):
        event = dict(hook_event_name="UserPromptSubmit", cwd=str(cwd), prompt=prompt)
        result = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(scripts / "breath.py"), *args],
                                cwd=cwd, input=json.dumps(event).encode(), capture_output=True, timeout=10)
        assert result.returncode == code, (result.stderr, result.stdout)
        return json.loads(result.stdout) if result.stdout else {}

    hook = ["--hook", "--project", str(root), "--worker", str(worker), "--ombre-src", str(adapter)]
    question = "#工程经验 开盖前要注意什么？"
    for mode in ("--query", "--handoff"):
        hit, = call(mode, question)["matches"]
        assert hit["text"] == note and hit["title"] == "镜片结露。"
    for prompt in (question, "#镜片17", "#工程经验"):
        context = call(*hook, prompt=prompt)["hookSpecificOutput"]["additionalContext"]
        assert f"AGENTS.md:1\n{note}" in context and "decisions.md" not in context
    worker.write_text(json.dumps({"project": str(root.parent)}), encoding="utf-8")
    assert not call(*hook, prompt="#镜片17", code=1)
    worker.write_text(json.dumps({"project": str(root)}), encoding="utf-8")
    # A scripts-only copy can still check the project, but cannot claim a complete draft check.
    lead = "不清楚授权的时候先看调度手册。"
    missing = call("--handoff", lead + question, code=1)
    assert missing["status"] == "partial" and missing["matches"][0]["text"] == note
    assert "dispatch_check" not in missing

    # The optional handbook belongs to the user. Never share a project worker.
    other = root.parent / "other-project"
    nested = root / "nested"
    other.mkdir()
    (nested / ".git").mkdir(parents=True)
    assert not call(*hook, cwd=other, prompt=question)
    assert not call("--handoff", question, cwd=other, code=1)["matches"]
    guide = root.parent / ".codex/skills/task-orchestrator/SKILL.md"
    guide.parent.mkdir(parents=True)
    shared = "**开盖前要注意什么？** #工程经验 先盖好观测室的灯罩。"
    guide.write_text("# Observatory handbook\n\n" + shared + "\n", encoding="utf-8")
    for mode in ("--query", "--handoff"):
        own, common = call(mode, question)["matches"]
        assert own["text"] == note and common["text"] == shared
        for cwd in (other, nested):
            result = call(mode, "开盖前要注意什么？", cwd=cwd)
            hit, = result["matches"]
            assert result["scope"] == "handbook-only"
            assert (hit["file"], hit["line"], hit["text"]) == (guide.as_posix(), 3, shared)
    for cwd in (root, other, nested):
        context = call(*hook, prompt=question, cwd=cwd)["hookSpecificOutput"]["additionalContext"]
        assert f"{guide.as_posix()}:3\n{shared}" in context
        assert (note in context) == (cwd == root)
    assert not call(*hook, prompt="继续", cwd=other)
    assert not call("--handoff", question, "--worker", str(worker), "--ombre-src", str(adapter),
                    cwd=other, code=1)["matches"]
    assert not call("--query", question, "--source", ledger.name)["matches"]
    index = other / "index.json"
    index.write_text(json.dumps(dict(generator="clear-engineering-navigation", schema=1,
                                     base=str(other), files=[])), encoding="utf-8")
    assert not call("--query", question, "--index", str(index), cwd=other)["matches"]
    # Listing this same file in its own directory must not duplicate the hit.
    (guide.parent / ".ce-breath-sources").write_text("SKILL.md\n", encoding="utf-8")
    assert len(call("--query", question, cwd=guide.parent)["matches"]) == 1
    guide.write_text(shared.replace("#工程经验", ""), encoding="utf-8")
    assert not call("--handoff", question, cwd=other)["matches"]
    guide.write_text(shared, encoding="utf-8")

    # Use the packaged method even when the installation is outside the user profile.
    installed = home / bundled.name
    shutil.copyfile(bundled, installed)
    expected = dict(method, file=installed.as_posix())
    probe = "接手的人照这句话会怎么做，按当前条件还对吗？"
    for mode in ("--query", "--handoff"):
        assert call(mode, probe, cwd=other)["matches"] == [expected]
    context = call(*hook, prompt=probe, cwd=other)["hookSpecificOutput"]["additionalContext"]
    assert context.count(method["text"]) == 1
    assert not call("--query", probe, "--source", ledger.name)["matches"]
    assert not call("--query", probe, "--index", str(index))["matches"]
    assert not call(*hook, prompt="昨天的派工记录在哪里？", cwd=other)

    for opening in (lead, "If authorization is unclear, check the coordination handbook first."):
        draft = opening + "\n" + question
        data = call("--handoff", draft)
        assert data["dispatch_check"] == expected
        assert [r["text"] for r in data["matches"]] == [note, shared]
        for cwd in (other, nested):
            data = call("--handoff", draft, cwd=cwd)
            assert data["dispatch_check"] == expected and data["scope"] == "handbook-only"
            assert [r["text"] for r in data["matches"]] == [shared]
        assert "dispatch_check" not in call("--query", draft, cwd=other)
    assert not call("--handoff", lead + "  ", code=2)
    assert "dispatch_check" not in call("--handoff", question)
    installed.write_text(method["text"].replace("#工程经验", ""), encoding="utf-8")
    partial = call("--handoff", lead + question, code=1)
    assert partial["status"] == "partial" and "dispatch_check" not in partial
    shutil.copyfile(bundled, installed)

    # Timeouts keep their failure status. Only a paired draft may consult current local text.
    item = "馆际借展的天文底片还放蓝框运输吗？"
    external = other / "external.json"
    external.write_text(json.dumps({"project": str(root)}), encoding="utf-8")
    for fault in ("TimeoutError('timed out')", "RuntimeError('Ledger worker returned HTTP 503')"):
        (adapter / "ledger_worker.py").write_text(
            "def client_recall(descriptor, project, records, query):\n"
            "    assert query == " + repr(item) + "\n    raise " + fault + "\n", encoding="utf-8")
        for options in ([], ["--worker", str(external), "--ombre-src", str(adapter)]):
            data = call("--handoff", lead + item, *options, code=1)
            assert data["status"] == "partial" and data["scope"] == "project-text-only" and data["issues"]
            assert data["dispatch_check"] == expected and "天文底片" in data["matches"][0]["text"]
        assert call("--handoff", item, code=1)["status"] == "unavailable"
        assert call("--query", item, code=1)["status"] == "unavailable"
        assert not call(*hook, prompt=item, code=1)
    (adapter / "ledger_worker.py").write_text(
        "def client_recall(descriptor, project, records, query):\n"
        "    raise RuntimeError('Ledger worker returned HTTP 403')\n", encoding="utf-8")
    assert call("--handoff", lead + item, code=1)["status"] == "unavailable"
    (adapter / "ledger_worker.py").write_text(
        "def client_recall(descriptor, project, records, query):\n"
        "    descriptor.write_text('{}', encoding='utf-8')\n"
        "    raise TimeoutError('timed out')\n", encoding="utf-8")
    assert call("--handoff", lead + item, code=1)["status"] == "unavailable"
    worker.write_text(json.dumps({"project": str(root)}), encoding="utf-8")

    (home / "disabled").touch()
    assert not call(*hook, prompt=question, cwd=other)
    assert "dispatch_check" not in call("--handoff", lead + item, code=1)
    assert not call("--handoff", question, cwd=other, code=1)["matches"]
    guide.unlink()
    assert not call(*hook, prompt="#工程经验")
    assert not call("--handoff", "#镜片17", code=1)["matches"]
    manifest.write_text(ledger.name + "\n", encoding="utf-8")


def run():
    with tempfile.TemporaryDirectory(prefix="ce-breath-") as folder, patch.dict(os.environ):
        # No test should read a real handbook or depend on its presence.
        os.environ["HOME"] = os.environ["USERPROFILE"] = str(Path(folder).resolve())
        root = Path(folder).resolve() / "project"
        root.mkdir()
        ledger = root / "decisions.md"
        cn = "馆际借展的天文底片原定用蓝框运输，现在改用泡棉内衬。 #方向变更"
        en = ("The observatory withdrew its plan to send telescope alarms by fax. "
              "The visitor desk still uses fax to confirm bookings. #方案否决")
        upload = "馆方已经撤销从网页上传星图底稿的做法，底稿改由制图室统一接收。 #方案否决"
        handoff = ("**撤回旧安排 · 手推车交接。** #方案否决 "
                   "原定由值守员把展品托盘送进恒温舱，后来决定交回保管室。"
                   "志愿者仍可用手推车运送饮用水。")
        ended = ("**The gallery stopped mailing glass negatives.** "
                 "The gift shop still mails printed postcards. #方案否决")
        ferry = ("**撤回河埠接运标本箱。** #方案否决 "
                 "过去由水运组在河埠点收标本箱，再交舟队。"
                 "居民仍可在河埠领取便民卡。")
        ledger.write_text(
            f"# Observatory\n\n{cn}\n\n{en}\n\n{upload}\n\n{handoff}\n\n{ended}\n\n{ferry}\n\n"
            "The museum selected copper wire for floor lights.\n\n"
            "```text\nNever carry lunar samples in canvas bags. #方案否决\n```\n",
            encoding="utf-8",
        )
        (root / ".ce-breath-sources").write_text(ledger.name + "\n", encoding="utf-8")
        check_hook(root, ledger, cn)
        check_experience(root, ledger)
        # Unlisted files must stay out, even when the query matches their marked text.
        (root / "unlisted.md").write_text(
            "The museum withdrew copper wire from floor lights. #方案否决\n", encoding="utf-8",
        )
        cn_query = "馆际借展的天文底片还放蓝框运输吗？"
        match, = recall(root, cn_query)
        assert Path(match["file"]).name == ledger.name and match["line"] == 3, match
        assert cn in match["text"] and "#方向变更" in match["tags"], match
        match, = recall(root, "Can we fax telescope alarms?", "--source", ledger.name)
        assert en in match["text"] and "#方案否决" in match["tags"], match
        match, = recall(root, "星图底稿画好了，能放到网页上再上传吗？")
        assert upload in match["text"], match
        detailed = "闭馆之前安排下周巡展的场地和人员，明天给各组确认。能否请值守员推车把托盘送到恒温舱？"
        match, = recall(root, detailed)
        assert handoff in match["text"], match
        paraphrase = "那改成这批山地样品呢？大家已经备好防潮箱，要不要请刚才那位同事跑一趟河埠，下午让舟队来接？"
        match, = recall(root, paraphrase)
        assert ferry in match["text"], match
        match, = recall(root, "Can the gallery resume mailing glass negatives?")
        assert ended in match["text"], match
        for query in ("蓝框", "fax", "Does the souvenir shop sell fax paper?",
                      "Could the visitor desk use fax to confirm bookings?",
                      "允许观众从网页上传观鸟照片吗？", "网页做好了，游客的照片可以上传吗？",
                      "星图寄出去了，网页上能看到快递进度吗？",
                      "志愿者明晚还可以用手推车把饮用水送过去吗？",
                      "Does the gift shop mail printed postcards?",
                      "居民想在河埠领取便民卡，水运组能替他去吗？",
                      "舟队已经返航，明天到河埠的人多吗？",
                      "copper wire for floor lights", "lunar samples in canvas bags"):
            assert not recall(root, query), query

        nested = root / "second-project"
        nested.mkdir()
        (nested / ".ce-breath-sources").write_text("../decisions.md\n", encoding="utf-8")
        assert not recall(nested, cn_query, expect_issue=True)

        index = root / "navigation.json"
        build = invoke(root, "build_navigation.py", "build", "--entry", ledger.name,
                       "--scope", ledger.name, "--output", str(index))
        assert build.returncode == 0, build.stderr
        new_cn = cn.replace("馆际借展的", "本季度馆际借展的")
        before = ledger.read_text(encoding="utf-8")
        ledger.write_text("\n" + before.replace(cn, new_cn), encoding="utf-8")
        match, = recall(root, cn_query, "--index", str(index))
        assert match["line"] == 4 and new_cn in match["text"], match
        ledger.write_text(before.replace("#方向变更", ""), encoding="utf-8")
        assert not recall(root, cn_query, "--index", str(index))
        ledger.unlink()
        assert not recall(root, cn_query, "--index", str(index), expect_issue=True)


if __name__ == "__main__":
    run()
    print("Breath regression checks passed.")
