"""Day 1: 音频击球候选检测（data_preview_90s.mp4）
原理：击球声是宽带尖锐瞬态，频谱通量(onset strength)会在击球帧出现尖峰。
输出：work/hit_candidates_audio.csv（时间、帧号、强度）+ 可视化 PNG。
"""
import numpy as np
import librosa
import csv

SR = 22050
FPS = 30.0  # 90s 测试集为 2700 帧 @30fps（见中期 PPT）
WAV = "work/preview90_audio.wav"

y, sr = librosa.load(WAV, sr=SR)
duration = len(y) / sr
print(f"audio duration: {duration:.2f}s")

# 高频增强：羽毛球击球声能量集中在高频段，球馆噪声（脚步、说话）偏低频
y_hp = librosa.effects.preemphasis(y, coef=0.97)

hop = 256  # ~11.6ms 时间分辨率
onset_env = librosa.onset.onset_strength(y=y_hp, sr=sr, hop_length=hop,
                                         aggregate=np.max)
times = librosa.times_like(onset_env, sr=sr, hop_length=hop)

# 自适应阈值 + 峰值挑选；最小间隔先取 0.25s（快速连贯回合可到 ~0.3s/拍，
# 真值核对阶段可放宽；中期的教训是 NMS 太狠会吞掉 9-15 帧间隔的连续击球）
med = np.median(onset_env)
mad = np.median(np.abs(onset_env - med)) + 1e-9
thresh = med + 6.0 * 1.4826 * mad
print(f"onset median={med:.3f}, adaptive thresh={thresh:.3f}")

min_dist = int(0.25 / (hop / sr))
peaks = librosa.util.peak_pick(onset_env,
                               pre_max=min_dist, post_max=min_dist,
                               pre_avg=min_dist, post_avg=min_dist,
                               delta=thresh - med, wait=min_dist)

rows = []
for p in peaks:
    t = times[p]
    s = onset_env[p]
    if s < thresh:
        continue
    rows.append((round(t, 3), int(round(t * FPS)), round(float(s), 3)))

print(f"candidates: {len(rows)}")
with open("work/hit_candidates_audio.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["time_sec", "frame", "onset_strength"])
    w.writerows(rows)

# 可视化
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(20, 5))
ax.plot(times, onset_env, lw=0.6, label="onset strength")
ax.axhline(thresh, color="r", ls="--", lw=0.8, label=f"thresh={thresh:.2f}")
for t, _, s in rows:
    ax.axvline(t, color="g", alpha=0.25, lw=0.5)
ax.set_xlabel("time (s)")
ax.set_title(f"Audio onset candidates: {len(rows)} hits in {duration:.0f}s")
ax.legend()
fig.tight_layout()
fig.savefig("work/onset_candidates.png", dpi=110)
print("saved work/onset_candidates.png")
