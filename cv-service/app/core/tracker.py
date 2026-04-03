"""
Simple IoU-based multi-object tracker.
Assigns persistent track IDs to detections across frames using IoU matching.
No external DeepSORT dependency — pure numpy/scipy.
"""
import numpy as np
from scipy.optimize import linear_sum_assignment
from app.core.config import settings


def _iou(box_a: list, box_b: list) -> float:
    """Compute IoU between two [x1,y1,x2,y2] boxes."""
    xa = max(box_a[0], box_b[0])
    ya = max(box_a[1], box_b[1])
    xb = min(box_a[2], box_b[2])
    yb = min(box_a[3], box_b[3])
    inter = max(0, xb - xa) * max(0, yb - ya)
    area_a = (box_a[2] - box_a[0]) * (box_a[3] - box_a[1])
    area_b = (box_b[2] - box_b[0]) * (box_b[3] - box_b[1])
    union = area_a + area_b - inter
    return inter / (union + 1e-7)


class Track:
    def __init__(self, track_id: int, box: list, label: str):
        self.track_id = track_id
        self.box = box
        self.label = label
        self.disappeared = 0
        self.counted = False


class SimpleTracker:
    def __init__(self):
        self._tracks: dict[int, Track] = {}
        self._next_id = 0
        self._total_count = 0
        self._count_by_class: dict[str, int] = {}

    def update(self, detections: list[dict]) -> list[dict]:
        """
        detections: [{label, x1, y1, x2, y2, conf}]
        Returns active tracks with IDs.
        """
        if not detections:
            for t in list(self._tracks.values()):
                t.disappeared += 1
                if t.disappeared > settings.MAX_DISAPPEARED:
                    del self._tracks[t.track_id]
            return []

        det_boxes = [[d["x1"], d["y1"], d["x2"], d["y2"]] for d in detections]
        track_ids = list(self._tracks.keys())

        if not track_ids:
            for d in detections:
                self._register(d)
        else:
            track_boxes = [self._tracks[tid].box for tid in track_ids]
            # Build IoU cost matrix
            cost = np.zeros((len(track_ids), len(det_boxes)))
            for i, tb in enumerate(track_boxes):
                for j, db in enumerate(det_boxes):
                    cost[i, j] = 1 - _iou(tb, db)

            row_ind, col_ind = linear_sum_assignment(cost)
            matched_tracks, matched_dets = set(), set()

            for r, c in zip(row_ind, col_ind):
                if cost[r, c] < (1 - settings.IOU_THRESHOLD):
                    tid = track_ids[r]
                    self._tracks[tid].box = det_boxes[c]
                    self._tracks[tid].label = detections[c]["label"]
                    self._tracks[tid].disappeared = 0
                    matched_tracks.add(r)
                    matched_dets.add(c)

            # Increment disappeared for unmatched tracks
            for i, tid in enumerate(track_ids):
                if i not in matched_tracks:
                    self._tracks[tid].disappeared += 1
                    if self._tracks[tid].disappeared > settings.MAX_DISAPPEARED:
                        del self._tracks[tid]

            # Register new detections
            for j, d in enumerate(detections):
                if j not in matched_dets:
                    self._register(d)

        # Count new tracks
        for t in self._tracks.values():
            if not t.counted:
                t.counted = True
                self._total_count += 1
                self._count_by_class[t.label] = self._count_by_class.get(t.label, 0) + 1

        return [
            {"track_id": t.track_id, "label": t.label,
             "x1": t.box[0], "y1": t.box[1], "x2": t.box[2], "y2": t.box[3]}
            for t in self._tracks.values()
        ]

    def _register(self, d: dict):
        t = Track(self._next_id, [d["x1"], d["y1"], d["x2"], d["y2"]], d["label"])
        self._tracks[self._next_id] = t
        self._next_id += 1

    def get_counts(self) -> dict:
        return {
            "total": self._total_count,
            "by_class": dict(self._count_by_class),
            "active_tracks": len(self._tracks),
        }

    def reset(self):
        self._tracks.clear()
        self._next_id = 0
        self._total_count = 0
        self._count_by_class.clear()
