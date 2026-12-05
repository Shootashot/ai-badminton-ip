"""extract_keyframes: 为每拍抽 t-0.2s / t / t+0.2s 三帧，拼成 MLLM 预标注用拼图
用法: python extract_keyframes.py <video> <tau_s> <tau_m> [n_per_sheet]
输出: work/out/keyframes_<base>/sheet_XX.png（每候选 1 行 3 帧）
"""
import sys, json, os, math
import numpy as np
import cv2

VIDEO = sys.argv[1]
TAU_S, TAU_M = float(sys.argv[2]), float(sys.argv[3])
PER = int(sys.argv[4]) if len(sys.argv) > 4 else 6
OUT = "work/out"
BASE = os.path.splitext(os.path.basename(VIDEO))[0]
KD = f"{OUT}/keyframes_{BASE}"
os.makedirs(KD, exist_ok=True)

hits = [json.loads(l) for l in open(f"{OUT}/hits_assigned_{BASE}.jsonl")]

cap = cv2.VideoCapture(VIDEO)
CELL_W, CELL_H = 640, 360
def grab(t):
    cap.set(cv2.CAP_PROP_POS_MSEC, max(0, t) * 1000)
    ok, fr = cap.read()
    return fr if ok else np.zeros((CELL_H, CELL_W, 3), np.uint8)

meta = []
for si in range(math.ceil(len(hits) / PER)):
    rows = []
    for hi in range(si * PER, min((si + 1) * PER, len(hits))):
        h = hits[hi]
        t = h["time_sec"]
        cells = []
        for dt in (-0.2, 0.0, 0.2):
            img = cv2.resize(grab(t + dt), (CELL_W, CELL_H))
            cv2.putText(img, f"{h['shot_id']} {h['player']} t={t+dt:+.3f}s",
                        (8, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            cells.append(img)
        rows.append(np.hstack(cells))
    cv2.imwrite(f"{KD}/sheet_{si:02d}.png", np.vstack(rows))
    for hi in range(si * PER, min((si + 1) * PER, len(hits))):
        meta.append({"sheet": si, "row": hi - si * PER, **hits[hi]})

cap.release()
with open(f"{KD}/meta.json", "w") as f:
    json.dump(meta, f, indent=2)
print(f"sheets: {len(meta)//PER + 1}, hits: {len(meta)} -> {KD}")
