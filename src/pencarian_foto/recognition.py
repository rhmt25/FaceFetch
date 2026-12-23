"""Adaptor model CVLFace dan penyelarasan wajah."""

from contextlib import contextmanager
from pathlib import Path
import hashlib
import os
import sys
import zipfile
from urllib.request import urlopen

MODEL_IDS = {
    "cvlface_kprpe": "minchul/cvlface_adaface_vit_base_kprpe_webface4m",
    "adaface_ir101": "minchul/cvlface_adaface_ir101_webface12m",
}
DETECTOR_PACK = ("https://github.com/deepinsight/insightface/releases/"
                 "download/v0.7/buffalo_l.zip")


def detector_file(cache, supplied=""):
    if supplied:
        path = Path(supplied)
        if not path.is_file():
            raise FileNotFoundError(path)
    else:
        cache = Path(cache)
        cache.mkdir(parents=True, exist_ok=True)
        path = cache / "det_10g.onnx"
        if not path.exists():
            archive = cache / "buffalo_l.zip"
            temporary = cache / "det_10g.onnx.part"
            try:
                import shutil
                with urlopen(DETECTOR_PACK, timeout=120) as response, archive.open("wb") as out:
                    shutil.copyfileobj(response, out)
                with zipfile.ZipFile(archive) as pack, temporary.open("wb") as out:
                    with pack.open("det_10g.onnx") as source:
                        shutil.copyfileobj(source, out)
                temporary.replace(path)
            finally:
                archive.unlink(missing_ok=True)
                temporary.unlink(missing_ok=True)
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return path, digest.hexdigest()


@contextmanager
def model_directory(path):
    previous = os.getcwd()
    sys.path.insert(0, str(path))
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(previous)
        sys.path.pop(0)


def align(rgb, landmarks):
    import cv2
    import numpy as np
    target = np.array([[38.2946, 51.6963], [73.5318, 51.5014],
                       [56.0252, 71.7366], [41.5493, 92.3655],
                       [70.7299, 92.2041]], dtype=np.float32)
    points = np.asarray(landmarks, dtype=np.float32)
    matrix, _ = cv2.estimateAffinePartial2D(points, target, method=cv2.LMEDS)
    if matrix is None:
        raise ValueError("Landmark tidak dapat disejajarkan.")
    crop = cv2.warpAffine(np.asarray(rgb), matrix, (112, 112), borderValue=0)
    transformed = points @ matrix[:, :2].T + matrix[:, 2]
    return crop, transformed.astype(np.float32)


class Recognizer:
    def __init__(self, name="adaface_ir101", device="auto", revision=None, flip=False):
        import torch
        from huggingface_hub import HfApi, snapshot_download
        from transformers import AutoModel
        if name not in MODEL_IDS:
            raise ValueError("Model tidak dikenal.")
        self.name = name
        self.flip = flip
        self.device = ("cuda" if torch.cuda.is_available() else "cpu") if device == "auto" else device
        repo = MODEL_IDS[name]
        self.revision = revision or HfApi().model_info(repo).sha
        local = snapshot_download(repo, revision=self.revision)
        with model_directory(Path(local).resolve()):
            try:
                self.model = AutoModel.from_pretrained(local, trust_remote_code=True)
            except SystemExit as exc:
                if name != "cvlface_kprpe":
                    raise RuntimeError(f"Model {name} menghentikan proses saat dimuat.") from exc
                raise RuntimeError(
                    f"Model {name} menghentikan pemuatan. KP-RPE dapat memerlukan "
                    "ekstensi C++/CUDA dan restart runtime. Gunakan AdaFace IR101."
                ) from exc
        self.model = self.model.to(self.device).eval()

    def embed(self, image, landmarks):
        import torch
        import numpy as np
        vector = self._embed(image, landmarks)
        if self.flip:
            points = np.asarray(landmarks, dtype=np.float32)[[1, 0, 2, 4, 3]].copy()
            points[:, 0] = np.asarray(image).shape[1] - 1 - points[:, 0]
            flipped = np.asarray(image)[:, ::-1].copy()
            vector = vector + self._embed(flipped, points)
        return (vector / np.linalg.norm(vector)).tolist()

    def _embed(self, image, landmarks):
        import torch
        import numpy as np
        crop, points = align(image, landmarks)
        tensor = torch.from_numpy(crop.copy()).permute(2, 0, 1).float()
        tensor = ((tensor / 255 - .5) / .5).unsqueeze(0).to(self.device)
        with torch.inference_mode():
            if self.name == "cvlface_kprpe":
                # CVLFace DFA mengembalikan landmark dalam koordinat 0–1.
                kp = torch.from_numpy(points / 112).unsqueeze(0).to(self.device)
                output = self.model(tensor, kp)
            else:
                output = self.model(tensor)
        if isinstance(output, (tuple, list)):
            output = output[0]
        elif hasattr(output, "embeddings"):
            output = output.embeddings
        if not isinstance(output, torch.Tensor) or output.ndim != 2:
            raise ValueError("Bentuk keluaran model tidak dikenali. Periksa versi model.")
        vector = output[0].detach().float().cpu().numpy()
        if not np.isfinite(vector).all() or np.linalg.norm(vector) == 0:
            raise ValueError("Model menghasilkan vektor tidak valid.")
        return vector / np.linalg.norm(vector)
