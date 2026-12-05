#!/usr/bin/env python3
"""消融实验：audio-only / motion-only / dual-threshold 的检测性能对比 + τs×τm F1 热图"""
import json, csv

feats = [json.loads(l) for l in open('out_local/hit_features_90s.jsonl')]
gt = [float(r['time_sec']) for r in csv.DictReader(open('hits_gt_final.csv'))]
TOL = 12 / 59.9589

def eval_at(tau_s, tau_m):
    det = [h for h in feats if h['strength'] >= tau_s and h['motion_spike'] >= tau_m]
    used = [False] * len(gt)
    tp = 0
    for h in det:
        best, bd = None, TOL + 1
        for gi, g in enumerate(gt):
            if not used[gi] and abs(h['time_sec'] - g) < bd:
                best, bd = gi, abs(h['time_sec'] - g)
        if best is not None and bd <= TOL:
            used[best] = True
            tp += 1
    fp, fn = len(det) - tp, len(gt) - tp
    p, r = tp / max(1, len(det)), tp / max(1, len(gt))
    f1 = 2 * p * r / max(1e-9, p + r)
    return dict(P=round(p, 3), R=round(r, 3), F1=round(f1, 3), det=len(det), TP=tp, FP=fp, FN=fn)

# audio-only：τm=0，扫描 τs
audio_rows = [(ts, eval_at(ts, 0)) for ts in [x / 2 for x in range(10, 32)]]
audio_best = max(audio_rows, key=lambda x: x[1]['F1'])
# motion-only：τs=0，扫描 τm
motion_rows = [(tm, eval_at(0, tm)) for tm in range(2, 22)]
motion_best = max(motion_rows, key=lambda x: x[1]['F1'])
dual_best = eval_at(8.0, 10)

print(f"audio-only  best τs={audio_best[0]}: {audio_best[1]}")
print(f"motion-only best τm={motion_best[0]}: {motion_best[1]}")
print(f"dual (τs=8, τm=10): {dual_best}")

json.dump(dict(audio_best_tau=audio_best[0], audio_best=audio_best[1],
               audio_curve=[[ts, r['P'], r['R'], r['F1']] for ts, r in audio_rows],
               motion_best_tau=motion_best[0], motion_best=motion_best[1],
               motion_curve=[[tm, r['P'], r['R'], r['F1']] for tm, r in motion_rows],
               dual=dual_best),
          open('ablation.json', 'w'), indent=1)
print('written ablation.json')

# τs×τm F1 热图（数据来自 eval_scan.json）
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

rows = json.load(open('eval_scan.json'))
taus_s = sorted(set(r['tau_s'] for r in rows))
taus_m = sorted(set(r['tau_m'] for r in rows))
Z = np.zeros((len(taus_m), len(taus_s)))
for r in rows:
    Z[taus_m.index(r['tau_m']), taus_s.index(r['tau_s'])] = r['F1']

fig, ax = plt.subplots(figsize=(6.6, 3.4), dpi=200)
im = ax.imshow(Z, aspect='auto', origin='lower', cmap='viridis',
               extent=[taus_s[0] - 0.25, taus_s[-1] + 0.25, taus_m[0] - 2.5, taus_m[-1] + 2.5],
               vmin=0, vmax=Z.max())
ax.set_xlabel(r'audio threshold $\tau_s$')
ax.set_ylabel(r'motion threshold $\tau_m$')
cb = fig.colorbar(im, ax=ax, pad=0.02)
cb.set_label('F1')
# 标注 best F1 点
ax.plot(8.0, 10, marker='*', color='white', markersize=16, linestyle='None',
        markeredgecolor='black', markeredgewidth=0.8)
ax.annotate('best F1 = 0.646\n(8.0, 10)', xy=(8.0, 10), xytext=(10.3, 6.5),
            color='white', fontsize=9,
            arrowprops=dict(arrowstyle='-', color='white', lw=1))
fig.tight_layout()
fig.savefig('figs/fig_heatmap.png', bbox_inches='tight')
print('written figs/fig_heatmap.png')
