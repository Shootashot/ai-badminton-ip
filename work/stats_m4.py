#!/usr/bin/env python3
"""M4: 全场统计 v2。归属 = 姿态规则（near 球员 stance=active → near hit）。
输出 stats_summary.md。"""
import json
from collections import Counter, defaultdict

hits = [json.loads(l) for l in open('shots_labeled.jsonl')]
for h in hits:
    h['player_rule'] = 'near' if h['stance'] == 'active' else 'far'

out = []
def p(s=''):
    out.append(s)
    print(s)

near_active = [h for h in hits if h['player_rule'] == 'near']
near_other = [h for h in hits if h['player_rule'] == 'far']  # 近端非主动姿态的候选 = 远端击球或噪声

p('# 数据统计摘要 v2（data.mp4, 450s, 307 候选 / 13 回合段）\n')
p('> 归属规则：关键帧中近端球员呈主动击球姿态（stance=active）→ 记为近端击球；')
p('> 其余候选视为远端击球或噪声事件。307 候选中 86 拍判定为近端主动击球。\n')

p('## 1. 候选构成')
p(f"- 近端主动击球: {len(near_active)} ({len(near_active)/len(hits)*100:.1f}%)")
p(f"- 其余（远端击球/移动/复位噪声）: {len(near_other)} ({len(near_other)/len(hits)*100:.1f}%)\n")

p('## 2. 你的球型分布（86 拍主动击球）')
c = Counter(h['shot_type'] for h in near_active)
for k, v in c.most_common():
    p(f"- {k}: {v} ({v/len(near_active)*100:.1f}%)")
p()

p('## 3. 你的主动权姿态分布（86 拍）')
c = Counter(h['stance'] for h in near_active)
for k, v in c.most_common():
    p(f"- {k}: {v} ({v/len(near_active)*100:.1f}%)")
p()

p('## 4. 你的正反手（可判拍数）')
sub = [h for h in near_active if h['hand'] != 'unknown']
c = Counter(h['hand'] for h in sub)
p(f"- 可判: {len(sub)} / {len(near_active)}")
for k, v in c.most_common():
    p(f"- {k}: {v} ({v/len(sub)*100:.1f}%)")
p()

p('## 5. 非主动候选的构成（噪声分析，支撑精确率讨论）')
c = Counter(h['shot_type'] for h in near_other)
for k, v in c.most_common():
    p(f"- {k}: {v} ({v/len(near_other)*100:.1f}%)")
p()

p('## 6. 回合结构')
by_rally = defaultdict(list)
for h in hits:
    by_rally[h['rally_id']].append(h)
lens = [len(v) for v in by_rally.values()]
p(f"- 回合段数: {len(by_rally)}；每段候选数 min={min(lens)}, max={max(lens)}, mean={sum(lens)/len(lens):.1f}\n")
p('| 段 | 候选数 | 你的主动击球 | 时长(s) | 时间区间 |')
p('|---|---|---|---|---|')
for rid in sorted(by_rally):
    sub = sorted(by_rally[rid], key=lambda h: h['time_sec'])
    n = sum(1 for h in sub if h['player_rule'] == 'near')
    dur = sub[-1]['time_sec'] - sub[0]['time_sec']
    p(f"| {rid} | {len(sub)} | {n} | {dur:.1f} | {sub[0]['time_sec']:.1f}–{sub[-1]['time_sec']:.1f} |")
p()

p('## 7. 节奏与强度')
t0, t1 = hits[0]['time_sec'], hits[-1]['time_sec']
dur_min = (t1 - t0) / 60
p(f"- 首拍 {t0:.1f}s → 末拍 {t1:.1f}s，跨度 {dur_min:.1f} min")
p(f"- 候选平均 {len(hits)/dur_min:.1f}/min；你的主动击球 {len(near_active)/dur_min:.1f}/min")
s_na = sorted(h['strength'] for h in near_active)
s_ot = sorted(h['strength'] for h in near_other)
med = lambda s: s[len(s)//2] if s else 0
p(f"- 击球强度（音频）: 你的主动击球 median={med(s_na):.1f}，其余候选 median={med(s_ot):.1f}")

open('stats_summary.md', 'w').write('\n'.join(out))
print('\nwritten stats_summary.md')
