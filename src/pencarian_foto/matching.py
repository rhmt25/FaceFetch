"""Skor kemiripan dan kategori hasil."""

import math


def normalize(vector):
    values = [float(x) for x in vector]
    norm = math.sqrt(sum(x * x for x in values))
    if not norm or not math.isfinite(norm):
        raise ValueError("Vektor kosong atau tidak valid.")
    return [x / norm for x in values]


def similarity(a, b):
    a, b = normalize(a), normalize(b)
    if len(a) != len(b):
        raise ValueError("Dimensi vektor berbeda.")
    return max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b))))


def best_match(faces, references):
    if not references:
        raise ValueError("Referensi belum tersedia.")
    if not faces:
        return None, None
    scores = [max(similarity(face, ref) for ref in references) for face in faces]
    index = max(range(len(scores)), key=scores.__getitem__)
    return scores[index], index


def categorize(score, high, low):
    if not -1 <= low <= high <= 1:
        raise ValueError("Ambang harus berada dalam rentang -1 sampai 1 dan low <= high.")
    if score is None:
        return "no_face"
    if not math.isfinite(score):
        raise ValueError("Skor tidak valid.")
    if score >= high:
        return "confident"
    if score >= low:
        return "review"
    return "unmatched"
