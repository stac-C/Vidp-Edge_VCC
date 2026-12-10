"""Lecture d'un fichier MP4 avec OpenCV (tâche phase 1 de Steve).

Usage : python -m vidp_edge.video_probe /videos/exemple.mp4
"""
import sys


def probe(path: str) -> dict:
    import cv2  # import tardif : le reste de l'Edge fonctionne sans OpenCV

    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise FileNotFoundError(f"Impossible d'ouvrir la vidéo : {path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 0.0
    declared = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width, height = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    read = 0
    while True:
        ok, _ = cap.read()
        if not ok:
            break
        read += 1
    cap.release()
    return {"path": path, "fps": round(fps, 2), "frames_declared": declared, "frames_read": read,
            "width": width, "height": height, "duration_s": round(read / fps, 2) if fps else None}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage : python -m vidp_edge.video_probe <fichier.mp4>")
    print(probe(sys.argv[1]))
