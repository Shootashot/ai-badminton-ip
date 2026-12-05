"""验证场地四角点：把标准场地网格 warp 回图像，看是否与白线重合。"""
import cv2
import numpy as np

img = cv2.imread("work/ref_frame.png")
# 图像坐标四角（far-left, far-right, near-right, near-left）
src = np.float32([[30, 432], [870, 385], [940, 660], [15, 700]])
# 标准场地（米）：双打 13.4 x 6.1，far-left=(0,0), far-right=(13.4,0), near-right=(13.4,6.1), near-left=(0,6.1)
W_M, H_M = 13.4, 6.1
dst = np.float32([[0, 0], [W_M, 0], [W_M, H_M], [0, H_M]])
H, _ = cv2.findHomography(dst, src)   # 场地米坐标 -> 图像像素

vis = img.copy()
SCALE = 60  # 每米像素
court = np.zeros((int(H_M * SCALE), int(W_M * SCALE), 3), np.uint8)

def to_img(pt_m):
    p = np.array([pt_m[0], pt_m[1], 1.0])
    q = H @ p
    return (int(q[0] / q[2]), int(q[1] / q[2]))

# 画场地线：边界、中线、发球线、双打后发球线
lines = []
# 边界
lines += [((0, 0), (W_M, 0)), ((W_M, 0), (W_M, H_M)), ((W_M, H_M), (0, H_M)), ((0, H_M), (0, 0))]
net_y = H_M / 2
lines += [((0, net_y), (W_M, net_y))]  # 网
# 中线（发球区分界）
lines += [((W_M / 2, net_y - 1.98), (W_M / 2, net_y + 1.98))]
# 前发球线（距网 1.98m）
lines += [((0, net_y - 1.98), (W_M, net_y - 1.98)), ((0, net_y + 1.98), (W_M, net_y + 1.98))]
# 双打后发球线（距底 0.76m）
lines += [((0, 0.76), (W_M, 0.76)), ((0, H_M - 0.76), (W_M, H_M - 0.76))]

for a, b in lines:
    cv2.line(vis, to_img(a), to_img(b), (0, 255, 255), 2)

# 九宫格
gx, gy = W_M / 3, H_M / 3
for i in range(1, 3):
    cv2.line(vis, to_img((gx * i, 0)), to_img((gx * i, H_M)), (255, 0, 255), 1)
    cv2.line(vis, to_img((0, gy * i)), to_img((W_M, gy * i)), (255, 0, 255), 1)
for gy_i in range(3):
    for gx_i in range(3):
        cx, cy = gx * (gx_i + 0.5), gy * (gy_i + 0.5)
        cv2.putText(vis, str(3 * (2 - gy_i) + gx_i + 1), to_img((cx, cy)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 0, 255), 2)

cv2.imwrite("work/homography_check.png", vis)
print("saved work/homography_check.png")
print("H =", H.tolist())
