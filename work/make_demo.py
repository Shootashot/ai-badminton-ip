"""make_demo: 用缓存检测 + 最终击球生成标注演示视频 + 击球归属
用法: python make_demo.py <video> <out.mp4> <tau_s> <tau_m>
"""
import sys, json, csv, math, os
import numpy as np
import cv2

VIDEO = sys.argv[1]
OUTVID = sys.argv[2]
TAU_S, TAU_M = float(sys.argv[3]), float(sys.argv[4])
OUT = "work/out"
BASE = os.path.splitext(os.path.basename(VIDEO))[0]

det = json.load(open(f"{OUT}/detections_{BASE}.json"))
FPS = det["fps"]
DET_EVERY = det["det_every"]
feats = [json.loads(l) for l in open(f"{OUT}/hit_features_{BASE}.jsonl")]
hits = [h for h in feats if h["strength"] >= TAU_S and h["motion_spike"] >= TAU_M]

# 击球归属：窗口内哪位球员运动幅度更大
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
    if not mots:
        return "unknown"
    return max(mots, key=mots.get)

assigned = []
for i, h in enumerate(hits):
    owner = owner_at(h["time_sec"])
    assigned.append({**h, "shot_id": f"S{i+1:03d}", "player": owner})

with open(f"{OUT}/hits_assigned_{BASE}.jsonl", "w") as f:
    for a in assigned:
        f.write(json.dumps(a) + "\n")
print(f"assigned hits: {len(assigned)}")

# 演示视频
hit_times = np.array([h["time_sec"] for h in assigned])
cap = cv2.VideoCapture(VIDEO)
W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
out = cv2.VideoWriter(OUTVID, cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H))
frame_map = {f["frame"]: f["boxes"] for f in frames}
fi = 0
while True:
    ok, fr = cap.read()
    if not ok:
        break
    if fi in frame_map:
        for b in sorted(frame_map[fi], key=lambda b: -b["area"])[:2]:
            x1, y1, x2, y2 = int(b["x1"]), int(b["y1"]), int(b["x2"]), int(b["y2"])
            color = (0, 220, 0) if b["fy"] >= 560 else (255, 160, 0)
            role = "near" if b["fy"] >= 560 else "far"
            cv2.rectangle(fr, (x1, y1), (x2, y2), color, 2)
            cv2.putText(fr, role, (x1, y1 - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
    t = fi / FPS
    near_hit = len(hit_times) > 0 and abs(hit_times - t).min() < 0.25
    if near_hit:
        cv2.rectangle(fr, (0, 0), (W, 70), (0, 0, 200), -1)
        cv2.putText(fr, "HIT DETECTED", (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 3)
    out.write(fr)
    fi += 1
cap.release(); out.release()
print(f"demo saved: {OUTVID}")
