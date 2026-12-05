"""生成核实短片：每个候选 ±0.6s，叠加编号/时间/我的初判颜色。
绿=疑似真击球 黄=存疑 红=疑似噪声。用户看片确认即可。
"""
import cv2, json, csv

FPS = 30.0
cands = list(csv.DictReader(open("work/hit_candidates_loose.csv")))
v = json.load(open("work/verdicts.json"))
verdicts = v["verdict"]
COLORS = {"TP": (0, 200, 0), "?": (0, 200, 255), "FP": (0, 0, 220)}
LABEL = {"TP": "HIT?", "?": "CHECK", "FP": "NOISE?"}

cap = cv2.VideoCapture("data_preview_90s.mp4")
W = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); H = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
out = cv2.VideoWriter("work/verify_reel.mp4", cv2.VideoWriter_fourcc(*"avc1"), FPS, (W, H))

for i, c in enumerate(cands):
    t = float(c["time_sec"])
    vd = verdicts[i]
    start = max(0.0, t - 0.6)
    cap.set(cv2.CAP_PROP_POS_MSEC, start * 1000)
    n = int(1.2 * FPS)
    for k in range(n):
        ok, fr = cap.read()
        if not ok:
            break
        ct = start + k / FPS
        # 候选时刻画竖线提示
        mark = ">>> HIT MOMENT <<<" if abs(ct - t) < 1 / FPS else ""
        cv2.rectangle(fr, (0, 0), (W, 90), COLORS[vd], -1)
        cv2.putText(fr, f"#{i}  t={t:.2f}s  {LABEL[vd]}  {mark}",
                    (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (255, 255, 255), 3)
        out.write(fr)

cap.release(); out.release()
print("reel saved: work/verify_reel.mp4")
