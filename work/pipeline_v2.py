"""pipeline_v2: M1(YOLO) + M2(音频候选 + 回合门控 + 归属) 重建版
用法: python pipeline_v2.py <video> [--gt hits_gt.csv]
产出 work/out/{rallies.json, hits.jsonl, overlay.mp4, eval.txt}
"""
import sys, json, csv, math
import numpy as np
import cv2

VIDEO = sys.argv[1] if len(sys.argv) > 1 else "data_preview_90s.mp4"
GT = None
for a in sys.argv[2:]:
    if a.endswith(".csv"):
        GT = a

_cap = cv2.VideoCapture(VIDEO)
FPS = _cap.get(cv2.CAP_PROP_FPS) or 30.0   # 从视频读取真实帧率（90s 测试集实测为 ~60fps）
_cap.release()
print(f"detected fps: {FPS:.2f}")
DET_EVERY = 3          # 每 3 帧检测一次（10Hz），GPU 上足够快
ROI = np.array([[150, 420], [1060, 430], [1180, 720], [200, 720]], np.int32)  # 粗略场地 ROI
MIN_AREA = 2500        # 过滤远处小人/邻场

# ---------- 音频候选 ----------
def audio_candidates(video):
    import librosa, subprocess, imageio_ffmpeg, os
    wav = "work/out/audio_tmp.wav"
    os.makedirs("work/out", exist_ok=True)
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
    # RMS 活动信号（0.1s 窗口）供回合门控
    rms = librosa.feature.rms(y=y, frame_length=2048, hop_length=hop)[0]
    return [(float(times[p]), float(env[p])) for p in peaks if env[p] >= thresh], times, rms

# ---------- YOLO 球员检测 ----------
def detect_players(video):
    from ultralytics import YOLO
    model = YOLO("yolo11n.pt")   # 自动下载到当前目录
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
                foot = ((x1 + x2) / 2, y2)
                inside = cv2.pointPolygonTest(ROI.astype(np.float32), foot, False) >= 0
                boxes.append({"frame": fi, "x1": x1, "y1": y1, "x2": x2, "y2": y2,
                              "area": area, "foot_x": foot[0], "foot_y": foot[1],
                              "inside": bool(inside), "conf": float(b.conf[0])})
            boxes = [b for b in boxes if b["area"] >= MIN_AREA and b["conf"] >= 0.4]
            frames.append({"frame": fi, "boxes": boxes})
        fi += 1
    cap.release()
    return frames, fi

# ---------- 主流程 ----------
def main():
    print("[1/4] audio candidates...")
    cands, times, rms = audio_candidates(VIDEO)
    print(f"      {len(cands)} audio candidates")

    print("[2/4] yolo detection...")
    frames, total_frames = detect_players(VIDEO)
    print(f"      {total_frames} frames, {len(frames)} sampled")

    # 每帧取面积最大的 2 个人框（球员离相机最近，观众/邻场更小更远），不做 ROI 硬过滤
    sample = []
    for frd in frames:
        ins = sorted(frd["boxes"], key=lambda b: -b["area"])[:2]
        sample.append((frd["frame"], ins))

    # 回合门控信号：两名球员在场 + （音频活动 或 运动）
    prev = {}
    rows = []
    rms_med = float(np.median(rms))
    for f, ins in sample:
        t = f / FPS
        motion = 0.0
        roles = {}
        for b in ins:
            role = "near" if b["foot_y"] >= 560 else "far"   # 粗略按屏幕上下分
            if role in prev:
                motion += math.hypot(b["foot_x"] - prev[role][0], b["foot_y"] - prev[role][1])
            roles[role] = (b["foot_x"], b["foot_y"])
        prev = roles
        ri = min(len(times) - 1, max(0, int(t / (times[1] - times[0]))))
        audio_active = rms[ri] >= 0.7 * rms_med
        active = len(ins) >= 2 and (audio_active or motion > 3.0)
        rows.append({"t": t, "n_inside": len(ins), "motion": motion, "active": active})

    # 平滑活动信号：滑动窗口 voting，合并 <2s 缺口
    acts = np.array([r["active"] for r in rows], dtype=bool)
    ts = np.array([r["t"] for r in rows])
    kernel = 5
    sm = np.convolve(acts.astype(int), np.ones(kernel), "same") >= 2
    segs = []
    i = 0
    while i < len(sm):
        if sm[i]:
            j = i
            while j + 1 < len(sm) and sm[j + 1]:
                j += 1
            segs.append([float(ts[i]), float(ts[j])])
            i = j + 1
        else:
            i += 1
    merged = []
    for s in segs:
        if merged and s[0] - merged[-1][1] < 2.0:
            merged[-1][1] = s[1]
        else:
            merged.append(s)
    rallies = [s for s in merged if s[1] - s[0] >= 2.0]
    print(f"[3/4] rally gating: {len(rallies)} rally segments")
    for i, s in enumerate(rallies):
        print(f"      R{i+1}: {s[0]:.1f}s - {s[1]:.1f}s ({s[1]-s[0]:.1f}s)")

    def in_rally(t):
        return any(s[0] <= t <= s[1] for s in rallies)

    hits = [{"time_sec": round(t, 3), "frame": int(round(t * FPS)),
             "onset_strength": round(s, 2), "in_rally": in_rally(t)}
            for t, s in cands]
    gated = [h for h in hits if h["in_rally"]]
    print(f"[4/4] hits: {len(hits)} raw -> {len(gated)} after gating")

    with open("work/out/rallies.json", "w") as f:
        json.dump([{"rally_id": f"R{i+1:03d}", "start_sec": s[0], "end_sec": s[1]}
                   for i, s in enumerate(rallies)], f, indent=2)
    with open("work/out/hits.jsonl", "w") as f:
        for h in gated:
            f.write(json.dumps(h) + "\n")

    if GT:
        gt = [float(r["time_sec"]) for r in csv.DictReader(open(GT))]
        tol = 12 / FPS  # ±12 帧容差（与中期一致）
        det = [h["time_sec"] for h in gated]
        used = [False] * len(gt); tp = 0
        for d in det:
            best, bd = -1, 1e9
            for gi, g in enumerate(gt):
                if not used[gi] and abs(g - d) < bd:
                    bd, best = abs(g - d), gi
            if best >= 0 and bd <= tol:
                used[best] = True; tp += 1
        fp = len(det) - tp; fn = len(gt) - tp
        p = tp / max(1, len(det)); r = tp / max(1, len(gt))
        f1 = 2 * p * r / max(1e-9, p + r)
        maes = []
        used2 = [False] * len(gt)
        for d in det:
            best, bd = -1, 1e9
            for gi, g in enumerate(gt):
                if not used2[gi] and abs(g - d) < bd:
                    bd, best = abs(g - d), gi
            if best >= 0 and bd <= tol:
                used2[best] = True; maes.append(bd)
        mae = float(np.mean(maes)) if maes else float("nan")
        txt = (f"GT={len(gt)} det={len(det)} TP={tp} FP={fp} FN={fn}\n"
               f"P={p:.3f} R={r:.3f} F1={f1:.3f} MAE={mae:.3f}s")
        print(txt)
        open("work/out/eval.txt", "w").write(txt)

if __name__ == "__main__":
    main()
