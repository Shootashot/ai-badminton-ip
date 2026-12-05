#!/usr/bin/env python3
"""用 38 拍正式真值重新扫描阈值，输出扫描表 + 绘图数据 eval_scan.json"""
import json, csv

feats = [json.loads(l) for l in open('out_local/hit_features_90s.jsonl')]
gt = [float(r['time_sec']) for r in csv.DictReader(open('hits_gt_final.csv'))]
TOL = 12 / 59.9589  # ±12 帧 ≈ ±0.2s，与中期一致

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
    fp = len(det) - tp
    fn = len(gt) - tp
    p = tp / max(1, len(det))
    r = tp / max(1, len(gt))
    f1 = 2 * p * r / max(1e-9, p + r)
    return dict(tau_s=tau_s, tau_m=tau_m, P=round(p, 3), R=round(r, 3), F1=round(f1, 3),
                det=len(det), TP=tp, FP=fp, FN=fn)

rows = []
for tau_m in (5, 10, 15, 20):
    for tau_s in [x / 2 for x in range(10, 32)]:  # 5.0–15.5
        rows.append(eval_at(tau_s, tau_m))
rows.sort(key=lambda r: -r['F1'])

print('top5 by F1:')
for r in rows[:5]:
    print(r)
print('\nrecall-first (7.5/10):', eval_at(7.5, 10))
print('balanced (9.5/10):', eval_at(9.5, 10))
print('precision-first (10.5/10):', eval_at(10.5, 10))

json.dump(rows, open('eval_scan.json', 'w'), indent=1)
print('\nwritten eval_scan.json,', len(rows), 'combos')
