import numpy as np
import cv2 as cv
from mp_pose import MPPose
from mp_persondet import MPPersonDet

# 33点骨架连线表（MediaPipe Pose）
POSE_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 7),
    (0, 4), (4, 5), (5, 6), (6, 8),
    (9, 10),
    (11, 12), (11, 13), (13, 15), (15, 17),
    (15, 19), (15, 21), (17, 19),
    (12, 14), (14, 16), (16, 18),
    (16, 20), (16, 22), (18, 20),
    (11, 23), (12, 24), (23, 24),
    (23, 25), (25, 27), (27, 29), (29, 31),
    (24, 26), (26, 28), (28, 30), (30, 32),
    (27, 31), (28, 32)
]


def visualize(image, poses):
    display_screen = image.copy()

    for pose in poses:
        bbox, landmarks_screen, landmarks_word, mask, heatmap, conf = pose

        # 绘制人体框
        bbox = bbox.astype(np.int32)
        cv.rectangle(display_screen, bbox[0], bbox[1], (0, 255, 0), 2)
        cv.putText(
            display_screen,
            f"{conf:.4f}",
            (bbox[0][0], bbox[0][1] + 12),
            cv.FONT_HERSHEY_DUPLEX,
            0.5,
            (0, 0, 255)
        )

        # 前33个关键点有效，后6个是附加输出
        landmarks_screen = landmarks_screen[:33, :]

        # 可见性阈值：第5列 > 0.8 认为可见
        keep_landmarks = landmarks_screen[:, 4] > 0.8

        # 连线
        for idx1, idx2 in POSE_CONNECTIONS:
            if keep_landmarks[idx1] and keep_landmarks[idx2]:
                x1, y1 = landmarks_screen[idx1, :2].astype(np.int32)
                x2, y2 = landmarks_screen[idx2, :2].astype(np.int32)
                cv.line(display_screen, (x1, y1), (x2, y2), (255, 255, 255), 2)

        # 关键点
        for i, (x, y) in enumerate(landmarks_screen[:, :2].astype(np.int32)):
            if keep_landmarks[i]:
                cv.circle(display_screen, (x, y), 3, (0, 0, 255), -1)

    return display_screen


if __name__ == '__main__':
    backend_id = cv.dnn.DNN_BACKEND_OPENCV
    target_id = cv.dnn.DNN_TARGET_CPU

    det_model = "models/person_detection_mediapipe_2023mar.onnx"
    pose_model = "models/pose_estimation_mediapipe_2023mar.onnx"
    img_path = "img/hipop.jpg"

    person_detector = MPPersonDet(
        modelPath=det_model,
        nmsThreshold=0.3,
        scoreThreshold=0.5,
        topK=5000,
        backendId=backend_id,
        targetId=target_id
    )
    pose_estimator = MPPose(
        modelPath=pose_model,
        confThreshold=0.8,
        backendId=backend_id,
        targetId=target_id
    )

    image = cv.imread(img_path)
    if image is None:
        print("read image failed")
        exit()

    persons = person_detector.infer(image)
    poses = []
    for p in persons:
        res = pose_estimator.infer(image, p)
        if res is not None:
            poses.append(res)

    out_img = visualize(image, poses)

    if len(persons) == 0:
        print("No person detected!")
    else:
        print(f"Person detected! count={len(persons)}")

    cv.namedWindow("result", cv.WINDOW_NORMAL)
    cv.imshow("result", out_img)
    cv.waitKey(0)
    cv.destroyAllWindows()
