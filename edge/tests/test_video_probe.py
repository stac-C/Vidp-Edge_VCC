import pytest

cv2 = pytest.importorskip("cv2")
np = pytest.importorskip("numpy")

from vidp_edge.video_probe import probe


def test_probe_reads_generated_video(tmp_path):
    path = str(tmp_path / "t.mp4")
    w = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 10, (64, 48))
    if not w.isOpened():
        pytest.skip("encodeur mp4v indisponible")
    for i in range(20):
        w.write(np.full((48, 64, 3), i * 10, dtype=np.uint8))
    w.release()
    info = probe(path)
    assert info["frames_read"] == 20 and info["width"] == 64
