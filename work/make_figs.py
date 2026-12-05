#!/usr/bin/env python3
"""生成结题报告图表到 work/figs/"""
import json, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from collections import Counter, defaultdict

os.makedirs('figs', exist_ok=True)
rows = json.load(open('eval_scan.json'))
hits = [json.loads(l) for l in open('shots_labeled.jsonl')]
for h in hits:
    h['player_rule'] = 'near' if h['stance'] == 'active' else 'far'

# ---- fig 1: P/R/F1 vs tau_s (tau_m=10) ----
sub = sorted([r for r in rows if r['tau_m'] == 10], key=lambda r: r['tau_s'])
xs = [r['tau_s'] for r in sub]
fig, ax = plt.subplots(figsize=(6.2, 3.4), dpi=200)
ax.plot(xs, [r['P'] for r in sub], 'o-', label='Precision', color='#1f77b4')
ax.plot(xs, [r['R'] for r in sub], 's-', label='Recall', color='#d62728')
ax.plot(xs, [r['F1'] for r in sub], '^-', label='F1', color='#2ca02c')
ax.axvline(8.0, color='gray', ls='--', lw=1)
ax.annotate('best F1=0.646\n($\\tau_s$=8.0, $\\tau_m$=10)', xy=(8.0, 0.646), xytext=(9.0, 0.72),
            arrowprops=dict(arrowstyle='->', color='gray'), fontsize=9)
ax.set_xlabel(r'audio strength threshold $\tau_s$ ($\tau_m$=10)')
ax.set_ylabel('score')
ax.set_ylim(0, 1.02)
ax.legend(loc='lower right', fontsize=9)
ax.grid(alpha=.3)
fig.tight_layout()
fig.savefig('figs/fig_threshold.png')
plt.close(fig)

# ---- fig 2: shot-type distribution (86 near-active) ----
na = [h for h in hits if h['player_rule'] == 'near']
c = Counter(h['shot_type'] for h in na)
order = ['defense_low', 'overhead_clear', 'overhead_attack', 'net', 'serve']
labels = ['Low defense', 'Clear', 'Attack', 'Net', 'Serve']
vals = [c.get(k, 0) for k in order]
fig, ax = plt.subplots(figsize=(5.6, 3.2), dpi=200)
bars = ax.bar(labels, vals, color=['#d62728', '#1f77b4', '#ff7f0e', '#2ca02c', '#7f7f7f'])
for b, v in zip(bars, vals):
    ax.text(b.get_x() + b.get_width() / 2, v + 0.6, f'{v}\n({v/len(na)*100:.1f}%)',
            ha='center', fontsize=9)
ax.set_ylabel('shots (n=86)')
ax.set_ylim(0, 50)
ax.set_title('Shot-type distribution (near player, active strokes)', pad=8)
ax.grid(axis='y', alpha=.3)
fig.tight_layout()
fig.savefig('figs/fig_shotdist.png')
plt.close(fig)

# ---- fig 3: per-rally candidates vs near-active ----
by_rally = defaultdict(list)
for h in hits:
    by_rally[h['rally_id']].append(h)
rids = sorted(by_rally)
tot = [len(by_rally[r]) for r in rids]
act = [sum(1 for h in by_rally[r] if h['player_rule'] == 'near') for r in rids]
fig, ax = plt.subplots(figsize=(6.4, 3.2), dpi=200)
x = np.arange(len(rids))
ax.bar(x, tot, color='#bbbbbb', label='all candidates')
ax.bar(x, act, color='#1f77b4', label='near-player active strokes')
ax.set_xticks(x)
ax.set_xticklabels(rids, fontsize=8)
ax.set_ylabel('count')
ax.legend(fontsize=9)
ax.set_title('Candidates vs. labeled active strokes per rally segment')
ax.grid(axis='y', alpha=.3)
fig.tight_layout()
fig.savefig('figs/fig_rally.png')
plt.close(fig)

# ---- fig 4: pipeline diagram ----
fig, ax = plt.subplots(figsize=(7.6, 4.4), dpi=200)
ax.axis('off')
boxes = [
    (0.5, 3.5, 'Fixed-camera video\n(59.96 fps) + audio'),
    (0.5, 2.4, 'M1: hit candidates\naudio onset strength\n+ motion spike (YOLOv11)'),
    (0.5, 1.3, 'M2: threshold filter\n$rally$ gating\n307 candidates / 13 segments'),
    (3.9, 2.4, 'M3: keyframe sheets\nMLLM pre-labeling\nshot type / stance / hand'),
    (3.9, 1.3, 'M4: stats & attribution\nstance-rule ownership'),
    (3.9, 0.2, 'Review report\n+ demo video'),
]
for x, y, t in boxes:
    ax.add_patch(plt.Rectangle((x, y), 3.0, 0.8, fc='#e8f0fb', ec='#1f77b4', lw=1.2))
    ax.text(x + 1.5, y + 0.4, t, ha='center', va='center', fontsize=9)
arr = dict(arrowstyle='->', color='#333333', lw=1.5)
ax.annotate('', xy=(2.0, 3.2), xytext=(2.0, 3.5), arrowprops=arr)
ax.annotate('', xy=(2.0, 2.1), xytext=(2.0, 2.4), arrowprops=arr)
ax.annotate('', xy=(3.9, 2.8), xytext=(3.5, 1.7), arrowprops=arr)
ax.annotate('', xy=(5.4, 2.4), xytext=(5.4, 2.1), arrowprops=arr)
ax.annotate('', xy=(5.4, 1.3), xytext=(5.4, 1.0), arrowprops=arr)
ax.set_xlim(0, 7.6); ax.set_ylim(0, 4.4)
fig.tight_layout()
fig.savefig('figs/fig_pipeline.png')
plt.close(fig)

# ---- fig 5: keyframe qualitative crops ----
# sheet_34: R011_S031 (overhead_attack) 在第2行；sheet_15: R007_S020 (defense_low wide stretch) 在第5行
def crop_row(sheet, row, out):
    im = Image.open(sheet)
    w, h = im.size          # 1920x2880, 8 rows x 3 cols
    rh = h // 8
    im.crop((0, row * rh, w, (row + 1) * rh)).save(out)
crop_row('kf_jpg/jpg/sheet_34.jpg', 1, 'figs/kf_attack.jpg')    # R011_S031 overhead_attack
crop_row('kf_jpg/jpg/sheet_15.jpg', 4, 'figs/kf_defense.jpg')   # R007_S020 defense_low

print('figs done:', os.listdir('figs'))
