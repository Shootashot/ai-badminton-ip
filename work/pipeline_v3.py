"""pipeline_v3: 音频候选 + YOLO 运动突增融合判定 + 评测
检测缓存到 work/out/detections.json，迭代规则不再重跑 YOLO。
"""
import sys, json, csv, math, os
import numpy as np
import cv2

VIDEO = sys.argv[1] if len(sys.argv) > 1 else "data_preview_90s.mp4"
GT = None
for a in sys.argv[2:]:
    if a.endswith(".csv"):
        GT = a

_cap = cv2.VideoCapture(VIDEO)
FPS = _cap.get(cv2.CAP_PROP_FPS) or 30.0
_cap.release()
DET_EVERY = 3
MIN_AREA = 2500
OUT = "work/out"
os.makedirs(OUT, exist_ok=True)


def audio_candidates(video):
    import librosa, subprocess, imageio_ffmpeg
    wav = f"{OUT}/audio_tmp.wav"
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([ff, "-y", "-v", "error", "-i", video, "-ac", "1", "-ar", "22050", wav], check=True)
    y, sr = librosa.load(wav, sr=22050)
    y_hp = librosa.effects.preemphasis(y, coef=0.97)
    hop = 256
    env = librosa.onset.onset_strength(y=y_hp, sr=sr, hop_length=hop, aggregate=np.max)
    times = librosa.times_like(env, sr=sr, hop_length=hop)
    med = np.median(env); mad = np.median(np.abs(env - med)) + 1e-9
    thresh = med + 3.5 * 1.4826 * mad
    md = int(0.25 / (hop / sr))
    peaks = librosa.util.peak_pick(env, pre_max=md, post_max=md, pre_avg=md,
                                   post_avg=md, delta=thresh - med, wait=md)
    return [(float(times[p]), float(env[p])) for p in peaks if env[p] >= thresh]


def detect_players(video):
    base = os.path.splitext(os.path.basename(video))[0]
    cache = f"{OUT}/detections_{base}.json"
    if os.path.exists(cache):
        return json.load(open(cache))
    from ultralytics import YOLO
    model = YOLO("yolo11n.pt")
    cap = cv2.VideoCapture(video)
    frames = []
    fi = 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        if fi % DET_EVERY == 0:
            res = model(fr, classes=[0], verbose=False)[0]
            boxes = []
            for b in res.boxes:
                x1, y1, x2, y2 = map(float, b.xyxy[0])
                area = (x2 - x1) * (y2 - y1)
                boxes.append({"x1": x1, "y1": y1, "x2": x2, "y2": y2, "area": area,
                              "fx": (x1 + x2) / 2, "fy": y2, "conf": float(b.conf[0])})
            boxes = [b for b in boxes if b["area"] >= MIN_AREA and b["conf"] >= 0.4]
            frames.append({"frame": fi, "boxes": boxes})
        fi += 1
    cap.release()
    json.dump({"fps": FPS, "det_every": DET_EVERY, "frames": frames},
              open(cache, "w"))
    return json.load(open(cache))


def main():
    print(f"detected fps: {FPS:.2f}")
    cands = audio_candidates(VIDEO)
    det = detect_players(VIDEO)
    frames = det["frames"]
    print(f"audio candidates: {len(cands)}, sampled frames: {len(frames)}")

    # 每个采样帧：取最大 2 人框，脚点位置
    tracks = []
    for frd in frames:
        ins = sorted(frd["boxes"], key=lambda b: -b["area"])[:2]
        pts = sorted([(b["fx"], b["fy"]) for b in ins], key=lambda p: -p[1])
        tracks.append((frd["frame"] / FPS, pts))
    ts_arr = np.array([t for t, _ in tracks])

    # 候选的运动突增特征：±0.3s 窗口内脚点位移最大值
    feats = []
    for t, s in cands:
        i0 = np.searchsorted(ts_arr, t - 0.3)
        i1 = np.searchsorted(ts_arr, t + 0.3)
        max_mot = 0.0
        for i in range(max(0, i0), min(len(tracks) - 1, i1)):
            t0, p0 = tracks[i]; t1, p1 = tracks[i + 1]
            for a, b in zip(p0, p1):
                max_mot = max(max_mot, math.hypot(b[0] - a[0], b[1] - a[1]))
        feats.append({"time_sec": round(t, 3), "frame": int(round(t * FPS)),
                      "strength": round(s, 2), "motion_spike": round(max_mot, 1)})

    with open(f"{OUT}/hit_features_{os.path.splitext(os.path.basename(VIDEO))[0]}.jsonl", "w") as f:
        for h in feats:
            f.write(json.dumps(h) + "\n")

    gt = [float(r["time_sec"]) for r in csv.DictReader(open(GT))] if GT else None

    def eval_rule(tau_s, tau_m):
        det_hits = [h for h in feats if h["strength"] >= tau_s and h["motion_spike"] >= tau_m]
        if not gt:
            return len(det_hits)
        tol = 12 / FPS
        used = [False] * len(gt); tp = 0
        for d in det_hits:
            best, bd = -1, 1e9
            for gi, g in enumerate(gt):
                if not used[gi] and abs(g - d["time_sec"]) < bd:
                    bd, best = abs(g - d["time_sec"]), gi
            if best >= 0 and bd <= tol:
                used[best] = True; tp += 1
        fp = len(det_hits) - tp; fn = len(gt) - tp
        p = tp / max(1, len(det_hits)); r = tp / max(1, len(gt))
        f1 = 2 * p * r / max(1e-9, p + r)
        return p, r, f1, len(det_hits), tp, fp, fn

    print("tau_strength  tau_motion   P      R      F1    det  TP  FP  FN")
    best = None
    if gt:
        for tau_s in [7.5, 8.5, 9.5, 10.5]:
            for tau_m in [0, 10, 20, 30, 40, 60, 80]:
                res = eval_rule(tau_s, tau_m)
                p, r, f1, nd, tp, fp, fn = res
                print(f"{tau_s:8.1f} {tau_m:10.1f}  {p:.3f}  {r:.3f}  {f1:.3f}  {nd:4d} {tp:3d} {fp:3d} {fn:3d}")
                if best is None or f1 > best[0]:
                    best = (f1, tau_s, tau_m)
        print(f"best: F1={best[0]:.3f} at tau_s={best[1]}, tau_m={best[2]}")
    else:
        # 无 GT 时输出默认规则结果
        keep = [h for h in feats if h["strength"] >= 8.5 and h["motion_spike"] >= 20]
        with open(f"{OUT}/hits_final.jsonl", "w") as f:
            for h in keep:
                f.write(json.dumps(h) + "\n")
        print(f"final hits: {len(keep)} (default rule)")


if __name__ == "__main__":
    main()
