# 公开稿的验证记录

[English](VALIDATION.md) | [简体中文](VALIDATION.zh-CN.md)

对象：`0.1.3-candidate`，包括下列方法修订。本记录随相关文件维护；线上内容以已发布提交为准。

## 当前依据

- [派单前回查测试](skills/clear-engineering/scripts/test_breath.py)使用虚构观测站、随包[带标主文](skills/clear-engineering/SKILL.zh-CN.md)副本和模拟检索进程。[调度手册](handbook/coordination.zh-CN.md)中英文首句均能单列 `dispatch_check`，保留原文和位置。已覆盖普通提问、空拟单、撤标、未配对与嵌套项目、指定来源、停用、超时、HTTP 503、请求被拒及配对失效。文字查找保留原错误及非零退出码。本组测试没有运行真实模型，也未衡量调度者遵守规则的频率。

- [breath 测试](skills/clear-engineering/scripts/test_breath.py)在隔离用户目录的 `~/.codex/skills/task-orchestrator/SKILL.md` 放置虚构的观测站手册。默认 `--query`、`--handoff` 和模拟提问事件均能同时找回手册带标原段与项目结果。在未配对目录和嵌套项目中，同一问题只返回手册原段。测试核对了原路径、行号和正文，覆盖撤标、去重、指定文件和索引、停用回查。工具不会安装手册。
- [breath 回归](skills/clear-engineering/scripts/test_breath.py)在 `.ce-breath-sources` 中将 `AGENTS.md` 与台账并列登记后，才查到该文件中的虚构 `#工程经验` 条目。类别、别名、指定来源、项目不匹配和停用钩子检查通过。配对的检索进程使用测试替身时，`--query`、`--handoff` 与提问钩子返回同一原段。
- [检索进程](integrations/ombre-brain/ledger_worker.py)隔离测试中，模拟向量计算耗时 5.6 秒。首次请求结束等待，后台更新完成，第二次查询返回原段。后台更新总时限为 90 秒，其中单次向量请求限时 30 秒，交互请求的等待上限仍为 3.5 秒。
- [原文查找回归](skills/clear-engineering/scripts/test_breath.py)用虚构的中英文决定运行实际命令，核对编辑、移动、撤标后返回的原文和位置，也检查项目边界，以及检索过程中原文发生变化的情况。新增用例验证了 `--handoff` 拒绝其他项目的检索进程，泛问召回测试时过滤无关原段，明确提到对象时保留命中。
- [可选筛选回归](integrations/ombre-brain/test_scope_reranker.py)使用固定的模型输出，检查同一条消息有两项决定获得支持的情况，并区分原段自己的标题与上层共用标题。同时检查了中文短列表中明确点名的不同主题。同一段的多个称呼只返回一次，名称有歧义或带排除条件时不会据此强选。回查只用当条消息，含糊的追问、改述或未进入候选的原段仍可能漏查。这些回归无法衡量其他项目和模型的命中率。
- 在隔离项目中，固定的上游版本、公开的三个适配文件、本机 BGE-M3 服务和可选的 ONNX 筛选完成了一次实测。命令和聊天钩子均返回了虚构决定的原文，单独应答时静默，检索进程正常停止。另一条相关提问遇到放在宽泛标题下的决定时没有找回原段。
- 本次在独立的虚构天文馆项目中，用固定版 Ombre-Brain、本机 BGE-M3 和 ONNX 筛选实测了 [worker](integrations/ombre-brain/ledger_worker.py) 和 [共享索引](integrations/ombre-brain/ledger_breath.py)。给 `serve` 加上 `--ce-scripts "<技能目录>/scripts"`，指定受信任的绝对路径以启用预热。一次查询超时后，后台仍补齐了全部 15 段，向量自检通过。聊天钩子和项目根目录下的 `breath.py --handoff "问题" --ombre-src "<Ombre 目录>/src" --worker "<私有目录>/worker.json"` 都找回了合问中的星图借阅、底片运输和夜场预约三段原文。只说“继续”或泛问召回测试时钩子静默。原命令不带 `--ce-scripts` 时也通过了单题检索。两个检索进程均正常停止。

- 已核对中英文主文的审核自问：对照送审做法判断预期结果，说明追加检查的依据，并在审结时写清通过的事项及实际检查的起止范围。源文和本机安装版的问句一致，两处 Skill 均通过 `quick_validate.py`。将公开版 `SKILL.md` 安装到项目中后，Codex 重新扫描并将它列为已启用。台账中关于决定变更和任务收尾的问句均与本机安装版的中英文正文一致。调度手册中批准方案前的问句已核对中英文，中文与现用调度手册一致。修改后，Codex 强制重扫仍将用户安装版列为已启用。

- 双语[主文](skills/clear-engineering/SKILL.zh-CN.md)和[台账说明](skills/clear-engineering/references/03-ledger-and-timeline.zh-CN.md#frozen-audit-records)的既有检查覆盖审单首行与复审范围、操作结果与固定原证、待办与交接缺口、停止扩读、单写与共写的选择、条目归属和会话 ID。本轮核对覆盖当前结果与后续安排、撤下失效说明、审核引用与冻结原件、哈希用途、版本比较与依据复用、部分保存失败，以及兼顾截图附件引用的局部文字修改。八个源文与安装文件的替换文字均已核对，新句无重复、被替代旧段已移除，三个原有锚点保留。源文与安装版相关正文一致，安装入口既有双语描述保留；UTF-8 读取、`git diff --check` 和两处 Skill 的 UTF-8 模式 `quick_validate.py` 均通过。具体写入工具和工程哈希范围未作规定；使用效果留待试行。

- 方法修订 `CE-RECORD-IN-PLACE-20261103` 更新双语[主文](skills/clear-engineering/SKILL.zh-CN.md)和[维护说明](skills/clear-engineering/references/03-ledger-and-timeline.zh-CN.md#record-updates)：合并相关信息、原位修正说明，按实际对象与条件更新验证结论和原证引用，不按消息或操作逐条追加。独立双语差量审核未发现维护时点或证据保留边界改变。公开及本机安装 Skill 的 `quick_validate.py` 均通过；四个变更文本一致，安装版英文前置信息保留。这些检查不证明实际工作量减少或接续改善。
- 方法修订 `CE-COMMITMENT-CHECK-20261031`（2026-10-31）更新双语[主文](skills/clear-engineering/SKILL.zh-CN.md)、[场景选择说明](skills/clear-engineering/references/01-judgment.zh-CN.md)及[虚构发布示例](skills/clear-engineering/examples/composed-publication.zh-CN.md)。关键词：原承诺、真实使用条件、反例、有限停止。修订以原需求作为判断方案的依据，并取消固定场景数量。
- 独立双语审核发现并修正了“经过审核”与“审核通过”的歧义。公开及本机安装 Skill 的 `quick_validate.py` 均通过；六个变更文件的 UTF-8 文本一致，保留安装版入口既有的双语描述。相对链接及新增文本的私人标识检查通过。
- 两个独立、无前文背景的情境检查使用更新后的入口：批量重命名方案因重新枚举已变化目录而违背确认预览，被否决并提出保留预览映射、处理目标名冲突；页面专用间距修改在已有充分 Chrome 证据时被接受，未扩大到无关测试。它们是虚构输入的推理检查，没有运行产品，也未与旧版 Skill 比较。
- 导航行为与限制在[参考 03](skills/clear-engineering/references/03-ledger-and-timeline.zh-CN.md#可选的本地自动目录)维护。
- [导航回归](skills/clear-engineering/scripts/test_build_navigation.py)于 2026-10-26 在公开及本机安装位置通过，使用独立临时材料。覆盖限定范围发现、来源与语境的变化／缺失／歧义、Markdown 解析与局部链接、标题绝对位置、读取／发现失败、源文与输出保护、跨盘渲染及输出字节／修改时间稳定。具体用例与断言保留在该脚本。
- 该次交付的 Skill 格式、公开／本机 UTF-8 一致性、双语说明、导航链接、差异格式及私人标识检查通过。接收任务随后确认真实项目的开篇语境、章节链接及局部链接筛选验收。这是接入反馈，不是实测减负数据。

- **从现象定位实现，按目标核对变更。** 双语[主文](skills/clear-engineering/SKILL.zh-CN.md)和[台账方法第 3、4 节](skills/clear-engineering/references/03-ledger-and-timeline.zh-CN.md#implementation-map)已按 UTF-8 重新读取，Skill 格式检查通过。一次独立会话按名称找到并读取安装版，在虚构样本中定位了决定结果的条件和共享调用方，区分了目标要求的改动、须保留的行为和能检出回归的断言。该次检查仅覆盖显式读取和静态推演，未验证自动触发或实际运行效果。

## 仍适用的依据

- 研究来源、作者与许可核查见[来源说明](skills/clear-engineering/references/06-case-evidence.zh-CN.md#source-licenses)。根目录和 Skill 目录的两份 [LICENSE](LICENSE) 内容一致，使用 `LicenseRef-CE-NoCapture-Anthropic-1.0`。两份 [MITNC-1.1.txt](MITNC-1.1.txt) 均与版权人换为 KZ 后的 [MITNC-1.1 上游模板](https://github.com/the-shop/mitnc/blob/8dea197056e82416279401cd7223d6ff8ad0f198/LICENSE) 逐字节一致。中英文许可链接均指向对应文件。第三方材料保留各自许可。视频音乐与音效的许可见随附[音频素材说明](media/HUASHU-DESIGN-LICENSE.txt)，没有新增第三方实现源码。
- [单文件示例](skills/clear-engineering/examples/single-file-tool.zh-CN.md)的既有自检曾实际通过；示例行为未变，未重复运行。

## 边界

上述检查支持文件内容、格式和引用，不证明真实任务效率、宿主自动加载或跨项目有效性。文件更新不证明已打开的会话重新读取。
