import cv2, os, time

MODEL = "models/face_detection_yunet_2023mar.onnx"
img = cv2.imread("./img/friends.jpg")

net = cv2.FaceDetectorYN.create(MODEL, "", (320, 320),
                                score_threshold=0.6, nms_threshold=0.3, top_k=5000)
net.setInputSize((img.shape[1], img.shape[0]))      # 原图尺寸

t0 = time.time()
_, faces = net.detect(img)
dt = (time.time() - t0) * 1000

print(f"输入 {img.shape[1]}x{img.shape[0]} | 推理 {dt:.0f} ms | 人脸 {0 if faces is None else len(faces)} 个")
print("-" * 60)

n = 0
for f in (faces if faces is not None else []):
    x, y, w, h = f[:4].astype(int)
    score = float(f[14])
    n += 1
    print(f"{n:2d}. conf={score:.3f}  box=({x:4d},{y:4d},{w:3d}x{h:3d})  area={w*h:6d}")

    cv2.rectangle(img, (x, y), (x + w, y + h), (0, 255, 0), 2)
    cv2.putText(img, f"{f[14]:.2f}", (x, max(y - 6, 12)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
    for i in range(5):                              # 5 个关键点
        cv2.circle(img, (int(f[4 + i * 2]), int(f[5 + i * 2])), 2, (0, 0, 255), -1)

print("-" * 60)
print(f"检出 {n} 人 | 总耗时 {dt:.0f} ms | {1000/dt:.2f} FPS")

# 保存输出文件
cv2.imwrite("result.jpg", img)
print("已保存结果到 result.jpg")

cv2.namedWindow("Face Detection", cv2.WINDOW_NORMAL)   # 可鼠标缩放
cv2.imshow("Face Detection", img)
cv2.waitKey(0)
cv2.destroyAllWindows()
