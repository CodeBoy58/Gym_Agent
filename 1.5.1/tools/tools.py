import os
import numpy as np
from fastdtw import fastdtw
from typing import Dict, Any

# ================== keypoints ==================
SHOULDER_R = 14
ELBOW_R = 15
WRIST_R = 16
SHOULDER_L = 11
ROOT = 0


# ================== load ==================
def load_npz(file_path):
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    data = np.load(file_path)

    # ⭐ 自动兼容不同key
    if "reconstruction" in data:
        return data["reconstruction"]

    # fallback：取第一个
    return data[list(data.files)[0]]


# ================== preprocessing ==================
def normalize_pose(pose):
    pose = pose.copy()
    pose = pose - pose[:, ROOT:ROOT + 1, :]

    scale = np.mean(
        np.linalg.norm(
            pose[:, SHOULDER_R] - pose[:, SHOULDER_L],
            axis=1
        )
    )
    return pose / (scale + 1e-8)


def compute_angle(a, b, c):
    v1 = a - b
    v2 = c - b
    cos = np.dot(v1, v2) / (
        np.linalg.norm(v1) * np.linalg.norm(v2) + 1e-8
    )
    return np.degrees(np.arccos(np.clip(cos, -1, 1)))


def elbow_angle(pose):
    return np.array([
        compute_angle(f[SHOULDER_R], f[ELBOW_R], f[WRIST_R])
        for f in pose
    ])


def smooth(x, k=7):
    if len(x) < k:
        return x
    w = np.ones(k) / k
    return np.convolve(x, w, mode="same")


def detect_swings(pose):
    wrist = pose[:, WRIST_R]

    speed = np.linalg.norm(np.diff(wrist, axis=0), axis=1)
    disp = np.linalg.norm(wrist - wrist[0], axis=1)

    speed = smooth(speed)
    disp = smooth(disp)

    speed_th = np.mean(speed) + 0.8 * np.std(speed)
    disp_th = np.mean(disp) + 0.6 * np.std(disp)
    rest_th = np.mean(speed) * 0.6

    swings = 0
    state = "REST"
    active_peak = False

    for i in range(len(speed)):
        if state == "REST":
            if speed[i] > speed_th and disp[i] > disp_th:
                state = "ACTIVE"
                active_peak = True

        elif state == "ACTIVE":
            if speed[i] < rest_th:
                if active_peak and disp[i] > disp_th:
                    swings += 1
                state = "REST"
                active_peak = False

    return swings


# ================== DTW ==================
def dtw_distance(a, b):
    return fastdtw(a, b, dist=lambda x, y: abs(x - y))[0]


def align_sequences(a, b):
    _, path = fastdtw(a, b, dist=lambda x, y: abs(x - y))
    return (
        np.array([a[i] for i, j in path]),
        np.array([b[j] for i, j in path])
    )


# ================== ⭐ MAIN TOOL ==================
def motion_compare(path_a: str, path_b: str) -> str:
    """
    ⭐ 统一输入：两个 npz 文件路径
    """

    print(f"🎯 MotionCompare:\nA={path_a}\nB={path_b}")

    try:
        pose_a = normalize_pose(load_npz(path_a))
        pose_b = normalize_pose(load_npz(path_b))

        swings_a = detect_swings(pose_a)
        swings_b = detect_swings(pose_b)

        ang_a = elbow_angle(pose_a)
        ang_b = elbow_angle(pose_b)

        dtw = dtw_distance(ang_a, ang_b)

        aligned_a, aligned_b = align_sequences(ang_a, ang_b)

        corr = np.corrcoef(aligned_a, aligned_b)[0, 1]
        cosine = np.dot(aligned_a, aligned_b) / (
            np.linalg.norm(aligned_a) * np.linalg.norm(aligned_b) + 1e-8
        )

        shape_dist = np.linalg.norm(aligned_a - aligned_b) / len(aligned_a)

        return f"""
动作对比结果:
DTW距离: {dtw:.2f}
相关性: {corr:.3f}
趋势相似度: {cosine:.3f}
形状差异: {shape_dist:.3f}
A挥拍次数: {swings_a}
B挥拍次数: {swings_b}
差异: {abs(swings_a - swings_b)}
""".strip()

    except Exception as e:
        return f"Motion分析错误: {e}"


# ================== Tool Executor ==================
class ToolExecutor:

    def __init__(self):
        self.tools: Dict[str, Dict[str, Any]] = {}

    def registerTool(self, name: str, description: str, func: callable):
        self.tools[name] = {
            "description": description,
            "func": func
        }

    def getTool(self, name: str):
        tool = self.tools.get(name)
        if not tool:
            raise ValueError(f"Tool not found: {name}")
        return tool["func"]

    def getAvailableTools(self) -> str:
        return "\n".join([
            f"- {name}: {info['description']}"
            for name, info in self.tools.items()
        ])