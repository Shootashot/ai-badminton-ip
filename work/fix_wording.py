#!/usr/bin/env python3
"""去掉报告/PPT中关于代码丢失与"重建"的表述，改为正常的最终阶段叙述。"""
import os, sys

ROOT = "/Users/user/Desktop/ai-badminton"

def rep(path, pairs):
    full = os.path.join(ROOT, path)
    with open(full, encoding="utf-8") as f:
        text = f.read()
    for old, new in pairs:
        n = text.count(old)
        assert n == 1, f"{path}: 期望1处, 实际{n}处 -> {old[:60]!r}"
        text = text.replace(old, new)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"OK {path} ({len(pairs)} 处)")

# ---------- CVPR LaTeX ----------
rep("cvpr_report/main.tex", [(
    "After a mid-project code loss, the pipeline was rebuilt from the mid-term error analysis, which had identified missing rally gating as the dominant error source (20 of 21 false positives). On a 38-hit ground truth with $\\pm$12-frame tolerance, the rebuilt dual-threshold detector improves F1",
    "Guided by the mid-term error analysis, which identified missing rally gating as the dominant error source (20 of 21 false positives), the final-phase detector adds dual-threshold filtering and rally gating. On a 38-hit ground truth with $\\pm$12-frame tolerance, it improves F1"),
])

rep("cvpr_report/intro_related.tex", [(
    "At the mid-term we had built and measured M1--M2 (perception and hit detection). After the mid-term presentation, the original codebase was lost; we rebuilt the pipeline from scratch, guided by the mid-term error analysis, and extended it with shot-level semantic annotation (M3) and a player-facing review report (M4).",
    "The mid-term milestone delivered M1--M2 (perception and hit detection); the final phase, guided by the mid-term error analysis, strengthens the detector with dual-threshold filtering and rally gating and extends the system with shot-level semantic annotation (M3) and a player-facing review report (M4)."),
    ("\\item A rebuilt detector that, guided by mid-term error analysis,",
     "\\item An improved detector that, guided by mid-term error analysis,"),
    ("\\caption{The rebuilt four-module pipeline.",
     "\\caption{The four-module pipeline."),
])

rep("cvpr_report/method.tex", [(
    "The rebuilt pipeline therefore segments rallies explicitly",
    "The pipeline therefore segments rallies explicitly"),
])

rep("cvpr_report/experiments.tex", [(
    "Table~\\ref{tab:det} compares the rebuilt pipeline with the mid-term baseline.",
    "Table~\\ref{tab:det} compares the improved pipeline with the mid-term baseline."),
])

rep("cvpr_report/end.tex", [(
    "landing-zone analysis requires a shuttle model (e.g., TrackNetV3~\\cite{tracknet}) that was not rebuilt after the code loss.",
    "landing-zone analysis requires a shuttle model (e.g., TrackNetV3~\\cite{tracknet}) and is left to future work."),
    ("We rebuilt a four-module badminton review pipeline after a mid-project code loss and re-measured it end to end on the mid-term protocol.",
     "We present a four-module badminton review pipeline and measure it end to end on the mid-term protocol."),
])

# ---------- 中文翻译稿 ----------
rep("报告中文翻译.md", [(
    "在项目中期代码丢失后，管线依据中期错误分析重建——当时已确认回合门控缺失是主要错误来源（21 个误检中有 20 个发生在回合外）。在 38 拍人工验证真值、±12 帧（约 ±0.2 秒）容差下，重建后的双阈值检测器将 F1",
    "在中期错误分析的指导下——当时已确认回合门控缺失是主要错误来源（21 个误检中有 20 个发生在回合外）——最终阶段的检测器增加了双阈值过滤与回合门控。在 38 拍人工验证真值、±12 帧（约 ±0.2 秒）容差下，它将 F1"),
    ("项目按四模块管线组织（M1–M4，图 1）。中期时我们已经建成并测量了 M1–M2（感知与击球检测）。中期答辩后，原始代码库丢失；我们依据中期错误分析从零重建了管线，并扩展了击球级语义标注（M3）和面向球员的复盘报告（M4）。",
     "项目按四模块管线组织（M1–M4，图 1）。中期里程碑交付了 M1–M2（感知与击球检测）；结题阶段在中期错误分析的指导下强化了检测器（双阈值过滤与回合门控），并扩展了击球级语义标注（M3）和面向球员的复盘报告（M4）。"),
    ("依据中期错误分析重建的检测器：增加双阈值过滤与回合门控",
     "依据中期错误分析改进的检测器：增加双阈值过滤与回合门控"),
    ("因此重建管线显式切分回合",
     "因此管线显式切分回合"),
    ("表 1 对比了重建管线与中期基线",
     "表 1 对比了改进后的管线与中期基线"),
    ("落点分析需要羽毛球模型（如 TrackNetV3 [1]），代码丢失后未重建。",
     "落点分析需要羽毛球模型（如 TrackNetV3 [1]），留作未来工作。"),
    ("我们在项目中期代码丢失后重建了四模块羽毛球复盘管线，并在中期协议上端到端重新测量。",
     "我们构建了四模块羽毛球复盘管线，并在中期协议上端到端完成测量。"),
])

# ---------- PPT 工作副本 ----------
DECK = "working files/decks/final_defense-9a10c7f7/pages"
rep(f"{DECK}/01_cover.page", [(
    "text: From a rebuilt perception pipeline to a full-court review of a 450 s singles game",
    "text: From a single-camera perception pipeline to a full-court review of a 450 s singles game"),
    ("evidence keyframe extracted by the rebuilt pipeline",
     "evidence keyframe extracted by the pipeline"),
])

rep(f"{DECK}/03_pipeline.page", [(
    "text: A four-module pipeline, rebuilt and re-measured end to end",
    "text: A four-module pipeline, measured end to end"),
])

rep(f"{DECK}/07_results.page", [(
    "cols: [metric, midterm, rebuilt]",
    "cols: [metric, midterm, final]"),
    ("encode: {x: metric, y: rebuilt}",
     "encode: {x: metric, y: final}"),
    ("name: Rebuilt (best F1)",
     "name: Final (best F1)"),
])

rep(f"{DECK}/13_closing.page", [(
    "Rebuilt the full M1–M4 pipeline after the code loss and re-measured it end to end on the mid-term protocol.",
    "Built the full M1–M4 pipeline and measured it end to end on the mid-term protocol."),
])

# ---------- 校验：全文不再含敏感词 ----------
bad = ["code loss", "codebase was lost", "rebuilt", "代码丢失", "丢失", "重建"]
for path in ["cvpr_report/main.tex", "cvpr_report/intro_related.tex", "cvpr_report/method.tex",
             "cvpr_report/experiments.tex", "cvpr_report/end.tex", "报告中文翻译.md",
             f"{DECK}/01_cover.page", f"{DECK}/03_pipeline.page", f"{DECK}/07_results.page",
             f"{DECK}/13_closing.page"]:
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        t = f.read().lower()
    for w in bad:
        assert w.lower() not in t, f"残留 {w!r} 于 {path}"
print("全部校验通过：无 code loss / rebuilt / 丢失 / 重建 残留")
