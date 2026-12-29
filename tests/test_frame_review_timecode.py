"""Gate V must ignore the review timecode, and only the review timecode."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
import numpy as np
from PIL import Image

spec = importlib.util.spec_from_file_location('frame_gate', Path(__file__).resolve().parents[1] / 'runtime/qc/final_frame_check.py')
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

class ReviewTimecodeTests(unittest.TestCase):
    sizes = [(1920, 1080), (1080, 1920), (854, 480)]

    def frame(self, w, h, timecode=True):
        """Light card with content inside the safe area, plus a fake timecode."""
        arr = np.full((h, w, 3), 245, dtype=np.uint8)
        arr[int(h * .15):int(h * .85), int(w * .15):int(w * .85)] = 30
        if timecode:
            font = int(h * 0.04)
            arr[8:24 + font, w - 24 - int(6.6 * font):w - 8] = 30
        return arr

    def edge_bleed(self, arr, review):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'frame.png'
            Image.fromarray(arr).save(path)
            defects, _ = gate.analyze_frame(path, review=review)
        return any(kind == 'edge-bleed' for _, kind, _ in defects)

    def test_timecode_is_ignored_in_review_cuts(self):
        for w, h in self.sizes:
            with self.subTest(size=(w, h)):
                self.assertFalse(self.edge_bleed(self.frame(w, h), review=True))

    def test_same_corner_still_blocks_a_final(self):
        for w, h in self.sizes:
            with self.subTest(size=(w, h)):
                self.assertTrue(self.edge_bleed(self.frame(w, h), review=False))

    def test_real_bleed_still_blocks_a_review_cut(self):
        for w, h in self.sizes:
            for side in ('left', 'right', 'top'):
                with self.subTest(size=(w, h), side=side):
                    arr = self.frame(w, h)
                    if side == 'left':
                        arr[h // 2:h // 2 + 20, :w // 2] = 30
                    elif side == 'right':
                        arr[h // 2:h // 2 + 20, w // 2:] = 30
                    else:
                        arr[:h // 2, w // 4:w // 4 + 20] = 30
                    self.assertTrue(self.edge_bleed(arr, review=True))

if __name__ == '__main__':
    unittest.main()
