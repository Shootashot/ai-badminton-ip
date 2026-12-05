"""assign_only: 只计算击球归属 + rally 切分，不生成演示视频（省时间/空间）
用法: python assign_only.py <video> <tau_s> <tau_m>
输出: work/out/hits_assigned_<base>.jsonl, rallies_<base>.json
"""
import sys, json, math, os
import numpy as np

VIDEO = sys.argv[1]
TAU_S, TAU_M = float(sys.argv[2]), float(sys.argv[3])
GAP = float(sys.argv[4]) if len(sys.argv) > 4 else 8.0
OUT = "work/out"
BASE = os.path.splitext(os.path.basename(VIDEO))[0]

det = json.load(open(f"{OUT}/detections_{BASE}.json"))
FPS = det["fps"]
feats = [json.loads(l) for l in open(f"{OUT}/hit_features_{BASE}.jsonl")]
hits = [h for h in feats if h["strength"] >= TAU_S and h["motion_spike"] >= TAU_M]

frames = det["frames"]
ts_arr = np.array([f["frame"] / FPS for f in frames])

def owner_at(t):
    i0 = np.searchsorted(ts_arr, t - 0.3)
    i1 = np.searchsorted(ts_arr, t + 0.3)
    mots = {}
    for i in range(max(0, i0), min(len(frames) - 1, i1)):
        b0 = sorted(frames[i]["boxes"], key=lambda b: -b["area"])[:2]
        b1 = sorted(frames[i + 1]["boxes"], key=lambda b: -b["area"])[:2]
        for k in range(min(len(b0), len(b1))):
            key = "near" if b0[k]["fy"] >= 560 else "far"
            d = math.hypot(b1[k]["fx"] - b0[k]["fx"], b1[k]["fy"] - b0[k]["fy"])
            mots[key] = mots.get(key, 0) + d
    return max(mots, key=mots.get) if mots else "unknown"

# rally 切分：击球间隔 > 8s 视为回合边界
rallies = []
cur = [hits[0]] if hits else []
for h in hits[1:]:
    if h["time_sec"] - cur[-1]["time_sec"] > GAP:
        rallies.append(cur); cur = [h]
    else:
        cur.append(h)
if cur:
    rallies.append(cur)

out_hits = []
for ri, ral in enumerate(rallies):
    for si, h in enumerate(ral):
        out_hits.append({**h, "rally_id": f"R{ri+1:03d}",
                         "shot_id": f"R{ri+1:03d}_S{si+1:03d}",
                         "player": owner_at(h["time_sec"])})

with open(f"{OUT}/hits_assigned_{BASE}.jsonl", "w") as f:
    for h in out_hits:
        f.write(json.dumps(h) + "\n")
with open(f"{OUT}/rallies_{BASE}.json", "w") as f:
    json.dump([{"rally_id": f"R{i+1:03d}",
                "start_sec": ral[0]["time_sec"] - 1.0,
                "end_sec": ral[-1]["time_sec"] + 1.0,
                "n_shots": len(ral)} for i, ral in enumerate(rallies)], f, indent=2)

print(f"hits: {len(out_hits)}, rallies: {len(rallies)}")
for i, ral in enumerate(rallies[:40]):
    print(f"  R{i+1:03d} {ral[0]['time_sec']:.1f}-{ral[-1]['time_sec']:.1f}s n={len(ral)}")
