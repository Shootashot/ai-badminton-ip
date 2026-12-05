# AI-Based Badminton Video Understanding and Amateur Rally Review System

> **MSBD6910 Independent Project** · Hong Kong University of Science and Technology
> **Zheng Yige** (21313711) · yzhengeh@connect.ust.hk

A single fixed side-view camera, an indoor amateur court, no specialized hardware — this project turns raw badminton practice footage into a structured rally log and a player-facing review report. The design principle is a chain of small, auditable artifacts: every number in the final report can be traced back to a keyframe image and a video timestamp.

![Pipeline](work/figs/fig_pipeline.png)

## Pipeline Overview

| Module | Function |
| --- | --- |
| **M1 — Perception & Candidate Generation** | Audio onset strength (librosa) is fused with YOLOv11-nano player motion spikes (max bounding-box displacement within ±0.3 s). Produces 496 raw hit candidates on the 90 s dev segment. |
| **M2 — Dual-Threshold Filtering & Rally Gating** | A candidate is kept only if *both* features clear their thresholds: `keep(t) ⇔ s(t) ≥ τs ∧ m(t) ≥ τm`. Consecutive kept hits separated by > 5 s start a new rally segment, indexing rallies R001–R013 and isolating out-of-rally noise. |
| **M3 — MLLM Evidence-Keyframe Annotation** | Three frames per candidate (`t−0.2 s`, `t`, `t+0.2 s`), tiled into contact sheets with watermarked shot IDs. An MLLM annotates shot type, stance and hand — all 307 full-court candidates labeled, zero missing. |
| **M4 — Statistics & Review Generation** | Aggregates distributions, per-rally tempo summaries and stance-rule attribution, and emits a five-section Chinese review report with a complete shot-ID evidence chain. |

## Key Results

| Item | Result |
| --- | --- |
| Hit detection (38-hit ground truth, ±12-frame tolerance) | **P = 0.525 · R = 0.842 · F1 = 0.646** (baseline F1 = 0.563, +0.083) |
| Ablation over feature modalities | Motion is the dominant feature; audio alone achieves perfect recall but cannot discriminate; the dual point maximizes precision at full recall |
| Full 450 s video | 13 rallies segmented, 307 candidates retained, **307/307 labeled** |
| Near-player profile (86 active strokes) | Defense-heavy: 48.8% low defense, 17.4% overhead clear, 16.3% overhead attack, 16.3% net |
| Noise breakdown (221 non-active candidates) | 77.8% are not real strokes — between-rally transitions, resets and ready poses, localized by rally gating |

Evaluation uses an 88-configuration threshold scan (τs × τm) computed from cached features — the full scan reproduces in seconds.

![Threshold landscape](work/figs/fig_heatmap.png)

## Deliverables

| File | Description |
| --- | --- |
| `CVPR_Report_Badminton_AI_Review.pdf` | Final report, 6 pages, CVPR format |
| `cvpr_report/` | LaTeX source of the report (`main.tex` + section files + figures + bibliography) |
| `final_defense/final_defense.pptx` | Final defense slides (13 pages) |
| `报告中文翻译.md` | Full Chinese translation of the report |
| `work/复盘报告_draft.md` | Player-facing Chinese review report (five sections, shot-ID evidence chain) |
| `work/out_local/demo_90s.mp4` | Demo overlay clip rendering detections on the footage (102 MB, excluded from git via `.gitignore` due to GitHub's file-size limit; reproducible with `work/make_demo.py`) |

## Repository Layout

```
├── cvpr_report/                 # LaTeX report source (CVPR format)
│   └── figures/                 # pipeline, threshold scan, heatmap, keyframe sheets
├── final_defense/               # defense slides (PPTX)
├── working files/decks/         # slide source (PPTD, one YAML page per slide)
└── work/                        # experiment scripts + auditable artifacts
    ├── pipeline_v3.py           # M1–M2: perception, dual-threshold filtering, rally gating
    ├── eval_scan.py             # 88-config τs×τm threshold scan from cached features
    ├── ablation.py              # modality ablation (audio-only / motion-only / dual)
    ├── extract_keyframes.py     # M3 evidence keyframe contact sheets
    ├── stats_m4.py              # M4 statistics aggregation
    ├── build_reel.py / make_demo.py  # demo overlay rendering
    ├── out_local/
    │   ├── hit_features_90s.jsonl    # 496 cached candidates (strength + motion spike)
    │   ├── hits_assigned.jsonl       # thresholded hits with rally IDs
    │   └── rallies_data.json         # rally segments R001–R013
    ├── hits_gt_final.csv        # 38-hit human-verified ground truth
    ├── shots_labeled.jsonl      # merged MLLM labels (307/307)
    └── stats_summary.md         # aggregated statistics
```

## Reproducing the Evaluation

All heavy stages ran on a rented RTX 5090 GPU server; evaluation, labeling aggregation and reporting run locally from cached features:

```bash
python3 work/eval_scan.py    # 88-configuration threshold scan (seconds)
python3 work/ablation.py     # modality ablation
python3 work/stats_m4.py     # aggregate labeled shots into statistics
```

Ground truth protocol: 38 hits on the 90 s dev split, human-verified per candidate keyframe, evaluation tolerance ±12 frames (≈ ±0.2 s). Thresholds are tuned on the dev split; the full-video run uses the balanced operating point (τs = 9.5, τm = 10) and is never used for tuning.

## Limitations (summary, see report §6)

- Motion-based attribution degenerates on the far player (small box jitters among background people) — replaced by a visually grounded stance rule.
- Hand labels are biased (78/78 forehand) — an MLLM labeling bias at side-camera distance, reported as a limitation, not a finding.
- Thresholds are tuned on one video / one session; transfer to other courts and camera angles is unverified.
- Landing-zone analysis requires a shuttle-tracking model (e.g. TrackNetV3) and is left to future work.

---

## 中文摘要

本项目面向业余羽毛球单打的 AI 复盘：单台固定侧视相机录制练习视频，系统通过四模块管线（M1 感知与候选生成 → M2 双阈值过滤与回合门控 → M3 MLLM 关键帧标注 → M4 统计与复盘报告生成）把原始素材转化为结构化回合日志和面向球员的中文复盘报告。在 38 拍人工验证真值（±12 帧容差）上，检测达到 P=0.525 / R=0.842 / F1=0.646；全场 450 秒视频切分出 13 个回合、307 个击球候选全部完成标注。所有中间产物都是可审计的小文件，报告中的每个数字都能回溯到关键帧与视频时间戳。
