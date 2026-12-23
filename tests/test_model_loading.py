import os
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from pencarian_foto.recognition import Recognizer


class ModelLoadingTests(unittest.TestCase):
    def test_model_exit_becomes_readable_error_and_restores_directory(self):
        torch = types.SimpleNamespace(cuda=types.SimpleNamespace(is_available=lambda: False))
        hub = types.SimpleNamespace(HfApi=Mock(), snapshot_download=lambda *args, **kwargs: str(Path.cwd()))
        auto = Mock()
        auto.from_pretrained.side_effect = SystemExit(0)
        transformers = types.SimpleNamespace(AutoModel=auto)
        before = os.getcwd()
        with patch.dict(sys.modules, {"torch": torch, "huggingface_hub": hub,
                                      "transformers": transformers}):
            with self.assertRaisesRegex(RuntimeError, "AdaFace IR101"):
                Recognizer("cvlface_kprpe", revision="test")
        self.assertEqual(os.getcwd(), before)

    def test_default_model_is_ir101(self):
        import inspect
        self.assertEqual(inspect.signature(Recognizer).parameters["name"].default, "adaface_ir101")


if __name__ == "__main__":
    unittest.main()
