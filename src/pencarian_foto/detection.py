"""Inferensi SCRFD ONNX dengan koordinat dalam piksel foto asli."""

import numpy as np


def nms(boxes, scores, threshold=0.4):
    if not len(boxes):
        return []
    order = scores.argsort()[::-1]
    keep = []
    while len(order):
        i = int(order[0])
        keep.append(i)
        rest = order[1:]
        if not len(rest):
            break
        lo = np.maximum(boxes[i, :2], boxes[rest, :2])
        hi = np.minimum(boxes[i, 2:], boxes[rest, 2:])
        inter = np.maximum(hi - lo, 0).prod(axis=1)
        area = np.maximum(boxes[:, 2:] - boxes[:, :2], 0).prod(axis=1)
        iou = inter / np.maximum(area[i] + area[rest] - inter, 1e-9)
        order = rest[iou <= threshold]
    return keep


class SCRFD:
    def __init__(self, path, size=1024, threshold=0.5, gpu=False):
        import onnxruntime as ort
        if size % 32:
            raise ValueError("Ukuran deteksi harus kelipatan 32.")
        providers = ["CPUExecutionProvider"]
        if gpu and "CUDAExecutionProvider" in ort.get_available_providers():
            providers.insert(0, "CUDAExecutionProvider")
        self.net = ort.InferenceSession(str(path), providers=providers)
        self.path = str(path)
        self.size, self.threshold = size, threshold
        self.input_name = self.net.get_inputs()[0].name
        count = len(self.net.get_outputs())
        if count not in (9, 15):
            raise ValueError("Model SCRFD harus memiliki output kotak dan lima landmark.")
        self.strides = [8, 16, 32] if count == 9 else [8, 16, 32, 64, 128]

    def _tile(self, rgb):
        import cv2
        h, w = rgb.shape[:2]
        scale = min(self.size / w, self.size / h)
        rw, rh = max(1, round(w * scale)), max(1, round(h * scale))
        canvas = np.zeros((self.size, self.size, 3), dtype=np.uint8)
        canvas[:rh, :rw] = cv2.resize(rgb, (rw, rh))
        blob = ((canvas.astype(np.float32) - 127.5) / 128).transpose(2, 0, 1)[None]
        outputs = self.net.run(None, {self.input_name: blob})
        boxes, scores, landmarks = [], [], []
        n = len(self.strides)
        for j, stride in enumerate(self.strides):
            score = np.asarray(outputs[j]).reshape(-1)
            dist = np.asarray(outputs[j + n]).reshape(-1, 4) * stride
            points = np.asarray(outputs[j + 2 * n]).reshape(-1, 5, 2) * stride
            side = self.size // stride
            yy, xx = np.mgrid[:side, :side]
            centers = np.stack([xx, yy], axis=-1).reshape(-1, 2) * stride
            if len(score) % len(centers):
                raise ValueError("Bentuk output SCRFD tidak sesuai ukuran masukan.")
            centers = np.repeat(centers, len(score) // len(centers), axis=0)
            selected = score >= self.threshold
            center, d = centers[selected], dist[selected]
            box = np.concatenate([center - d[:, :2], center + d[:, 2:]], axis=1)
            kps = points[selected] + center[:, None, :]
            box[:, [0, 2]] /= rw / w
            box[:, [1, 3]] /= rh / h
            kps[:, :, 0] /= rw / w
            kps[:, :, 1] /= rh / h
            boxes.extend(box)
            scores.extend(score[selected])
            landmarks.extend(kps)
        return (np.asarray(boxes).reshape(-1, 4), np.asarray(scores),
                np.asarray(landmarks).reshape(-1, 5, 2))

    def detect(self, image, tile_size=0):
        rgb = np.asarray(image)
        h, w = rgb.shape[:2]
        regions = [(0, 0, w, h)]
        if tile_size and max(w, h) > tile_size:
            def positions(length):
                if length <= tile_size:
                    return [0]
                return sorted(set(range(0, length - tile_size + 1, max(1, int(tile_size * .75))))
                              | {length - tile_size})
            regions += [(x, y, min(w, x + tile_size), min(h, y + tile_size))
                        for y in positions(h) for x in positions(w)]
        boxes, scores, points = [], [], []
        for x, y, right, bottom in regions:
            b, s, p = self._tile(rgb[y:bottom, x:right])
            b += np.array([x, y, x, y])
            p += np.array([x, y])
            boxes.extend(b)
            scores.extend(s)
            points.extend(p)
        if not scores:
            return []
        boxes, scores, points = np.array(boxes), np.array(scores), np.array(points)
        return [{"box": boxes[i].tolist(), "landmarks": points[i].tolist(),
                 "confidence": float(scores[i])} for i in nms(boxes, scores)]
