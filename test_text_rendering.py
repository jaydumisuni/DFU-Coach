import ast
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import ImageDraw
import dfu_coach as core
from coach_state import Coach
import coach_ui

BAD = ("\u00c2\u00b7", "\u00e2\u20ac", "\u00e2\u02c6", "\u00c3\u2014", "\ufffd")

class TextRenderingTests(unittest.TestCase):
    def test_no_corrupted_source_literals(self):
        for file in ("coach_ui.py", "coach_state.py", "dfu_coach.py"):
            tree = ast.parse(Path(__file__).with_name(file).read_text(encoding="utf-8"))
            bad = [(getattr(node, "lineno", 0), ascii(node.value))
                   for node in ast.walk(tree) if isinstance(node, ast.Constant)
                   and isinstance(node.value, str) and any(m in node.value for m in BAD)]
            self.assertFalse(bad, (file, bad))

    def test_actual_drawn_labels_and_details(self):
        s = Coach()
        s.observe([core.Endpoint("fixture", "Normal", "Apple")], "iPhone8,4", 1, 1)
        v = s.view(1)
        drawn = []
        original = ImageDraw.ImageDraw.text
        def record(draw, xy, text, *args, **kwargs):
            drawn.append(text)
            return original(draw, xy, text, *args, **kwargs)
        with patch.object(ImageDraw.ImageDraw, "text", record):
            frame, targets = coach_ui.render(v, 0)
            coach_ui.render_details(frame, v, s.product)
        self.assertTrue({"dfu", "recovery", "more"} <= set(targets))
        for label in ("\u2212", "\u00d7", "USB detected \u00b7 Normal", "Show more  \u203a", "Reading\u2026"):
            with self.subTest(label=label):
                self.assertIn(label, drawn)
        self.assertFalse([ascii(t) for t in drawn if any(m in t for m in BAD)])

    def test_recovery_pending_and_unknown_instructions(self):
        s = Coach()
        s.observe([core.Endpoint("fixture", "Recovery", "Apple")], "iPhone8,4", 1, 1)
        self.assertEqual(s.view(1).instruction, "Recovery detected. Checking USB again\u2026")
        s = Coach()
        s.observe([core.Endpoint("fixture", "Normal", "Apple")], None, 1, 1)
        self.assertIn("Identifying device automatically\u2026", s.view(1).instruction)
