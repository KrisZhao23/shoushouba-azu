"""Exercise the public breath command against fictional ledgers in a temporary project."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile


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
    from unittest.mock import patch
    from types import SimpleNamespace

    args = Namespace(source=[], index=[], ombre_src=root, endpoint=root / "local.json", cache_dir=root, worker=None)
    (root / "ledger_breath.py").touch()
    args.endpoint.write_text("{}", encoding="utf-8")
    event = dict(hook_event_name="UserPromptSubmit", cwd=str(root), prompt="current question")
    assert breath.hook_query(event, root) == event["prompt"]
    assert not breath.hook_query(dict(event, cwd=str(root.parent)), root)
    assert not breath.hook_query(dict(event, hook_event_name="Stop"), root)
    assert not breath.hook_query(dict(event, prompt="继续。"), root)
    assert breath.hook_query(dict(event, prompt="继续用原来的数据库？"), root)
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


def run():
    with tempfile.TemporaryDirectory(prefix="ce-breath-") as folder:
        root = Path(folder)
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
