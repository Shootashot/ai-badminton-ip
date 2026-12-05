"""Day 1b: 低阈值捞候选 + 抽帧拼图，供视觉核实。
每个候选取 t-0.2s / t / t+0.2s 三帧，4 候选一张拼图。
输出 work/sheets/sheet_XX.png 和 work/hit_candidates_loose.csv
"""
import numpy as np, librosa, csv, cv2, os, math

SR, FPS = 22050, 30.0
VIDEO = "data_preview_90s.mp4"
os.makedirs("work/sheets", exist_ok=True)

y, sr = librosa.load("work/preview90_audio.wav", sr=SR)
y_hp = librosa.effects.preemphasis(y, coef=0.97)
hop = 256
env = librosa.onset.onset_strength(y=y_hp, sr=sr, hop_length=hop, aggregate=np.max)
times = librosa.times_like(env, sr=sr, hop_length=hop)
med = np.median(env); mad = np.median(np.abs(env - med)) + 1e-9
k = 3.5
thresh = med + k * 1.4826 * mad
min_dist = int(0.25 / (hop / sr))
peaks = librosa.util.peak_pick(env, pre_max=min_dist, post_max=min_dist,
                               pre_avg=min_dist, post_avg=min_dist,
                               delta=thresh - med, wait=min_dist)
cands = [(round(float(times[p]), 3), int(round(times[p] * FPS)), round(float(env[p]), 2))
         for p in peaks if env[p] >= thresh]
print(f"thresh={thresh:.2f}, candidates={len(cands)}")
with open("work/hit_candidates_loose.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["time_sec", "frame", "onset_strength"]); w.writerows(cands)

cap = cv2.VideoCapture(VIDEO)
def grab(t):
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ok, fr = cap.read()
    return fr if ok else None

CELL_W, CELL_H = 480, 270
PER_SHEET = 4
for si in range(math.ceil(len(cands) / PER_SHEET)):
    rows = []
    for ci in range(si * PER_SHEET, min((si + 1) * PER_SHEET, len(cands))):
        t, fr_no, s = cands[ci]
        cells = []
        for dt in (-0.2, 0.0, 0.2):
            img = grab(max(0, t + dt))
            if img is None:
                img = np.zeros((CELL_H, CELL_W, 3), np.uint8)
            img = cv2.resize(img, (CELL_W, CELL_H))
            cv2.putText(img, f"#{ci} t={t + dt:+.3f}s str={s}", (8, 24),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
            cells.append(img)
        rows.append(np.hstack(cells))
    sheet = np.vstack(rows)
    cv2.imwrite(f"work/sheets/sheet_{si:02d}.png", sheet)
cap.release()
print("sheets saved:", len(os.listdir('work/sheets')))
