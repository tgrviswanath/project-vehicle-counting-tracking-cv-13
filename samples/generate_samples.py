"""
Generate sample videos for cv-13 Vehicle Counting & Tracking.
Run: pip install opencv-python-headless numpy && python generate_samples.py
Output: 2 MP4 videos — highway traffic, intersection.
"""
import cv2
import numpy as np
import os

OUT = os.path.dirname(__file__)
W, H, FPS, FRAMES = 640, 480, 25, 150


def save_video(frames, name):
    path = os.path.join(OUT, name)
    out = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H))
    for f in frames:
        out.write(f)
    out.release()
    print(f"  created: {name}  ({len(frames)} frames)")


def draw_car(img, x, y, w, h, color):
    cv2.rectangle(img, (x, y + h // 3), (x + w, y + h), color, -1)
    pts = np.array([[x + w // 6, y + h // 3], [x + w // 4, y],
                    [x + 3 * w // 4, y], [x + 5 * w // 6, y + h // 3]], np.int32)
    cv2.fillPoly(img, [pts], color)
    for wx in [x + w // 8, x + w - w // 8 - h // 3]:
        cv2.circle(img, (wx + h // 6, y + h + h // 8), h // 4, (30, 30, 30), -1)


def highway_video():
    cars = [
        {"x": -160, "y": 160, "speed": 5, "color": (50, 50, 200), "lane": 0},
        {"x": -160, "y": 240, "speed": 4, "color": (50, 200, 50), "lane": 1},
        {"x": 200, "y": 160, "speed": 6, "color": (200, 50, 50), "lane": 0},
        {"x": 400, "y": 240, "speed": 3, "color": (200, 200, 50), "lane": 1},
        {"x": -160, "y": 320, "speed": 5, "color": (200, 50, 200), "lane": 2},
    ]
    frames = []
    for f in range(FRAMES):
        img = np.full((H, W, 3), (80, 80, 80), dtype=np.uint8)
        # road markings
        for x in range(0, W, 80):
            offset = (f * 4) % 80
            cv2.rectangle(img, (x - offset, 205), (x - offset + 50, 218), (255, 255, 255), -1)
            cv2.rectangle(img, (x - offset, 285), (x - offset + 50, 298), (255, 255, 255), -1)
        cv2.line(img, (0, 160), (W, 160), (255, 255, 0), 2)
        cv2.line(img, (0, 360), (W, 360), (255, 255, 0), 2)
        for car in cars:
            car["x"] = (car["x"] + car["speed"]) % (W + 160) - 160
            draw_car(img, car["x"], car["y"], 120, 50, car["color"])
        cv2.putText(img, f"Frame: {f+1}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        frames.append(img)
    return frames


def intersection_video():
    h_cars = [{"x": -140, "speed": 4, "color": (50, 100, 220)},
              {"x": 200, "speed": 5, "color": (50, 200, 80)}]
    v_cars = [{"y": -100, "speed": 3, "color": (220, 80, 50)},
              {"y": 200, "speed": 4, "color": (220, 200, 50)}]
    frames = []
    for f in range(FRAMES):
        img = np.full((H, W, 3), (90, 90, 90), dtype=np.uint8)
        # roads
        cv2.rectangle(img, (0, 200), (W, 280), (70, 70, 70), -1)
        cv2.rectangle(img, (280, 0), (360, H), (70, 70, 70), -1)
        # markings
        for x in range(0, 280, 60):
            cv2.rectangle(img, (x, 235), (x + 40, 245), (255, 255, 255), -1)
        for x in range(360, W, 60):
            cv2.rectangle(img, (x, 235), (x + 40, 245), (255, 255, 255), -1)
        # traffic light
        cv2.rectangle(img, (370, 150), (390, 200), (40, 40, 40), -1)
        light_color = (0, 255, 0) if (f // 40) % 2 == 0 else (0, 0, 255)
        cv2.circle(img, (380, 175), 10, light_color, -1)
        for car in h_cars:
            car["x"] = (car["x"] + car["speed"]) % (W + 140) - 140
            draw_car(img, car["x"], 210, 100, 45, car["color"])
        for car in v_cars:
            car["y"] = (car["y"] + car["speed"]) % (H + 100) - 100
            draw_car(img, 290, car["y"], 55, 100, car["color"])
        cv2.putText(img, f"Frame: {f+1}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        frames.append(img)
    return frames


if __name__ == "__main__":
    print("Generating cv-13 samples...")
    save_video(highway_video(), "sample_highway.mp4")
    save_video(intersection_video(), "sample_intersection.mp4")
    print("Done — 2 videos in samples/")
