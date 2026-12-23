import ast
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class NotebookTests(unittest.TestCase):
    def test_main_inputs_are_at_top(self):
        notebook = json.loads((ROOT / "notebooks/pencarian_foto.ipynb").read_text(encoding="utf-8"))
        forms = [i for i, cell in enumerate(notebook["cells"])
                 if cell["cell_type"] == "code" and "#@param" in "".join(cell["source"])]
        self.assertEqual(forms, [1])
        form = "".join(notebook["cells"][1]["source"])
        for name in ("link_foto_acara", "link_foto_referensi", "link_sesi_lama", "izin_model"):
            self.assertIn(name, form)

    def test_cells_compile_and_have_no_outputs(self):
        notebook = json.loads((ROOT / "notebooks/pencarian_foto.ipynb").read_text(encoding="utf-8"))
        self.assertEqual(notebook["nbformat"], 4)
        for cell in notebook["cells"]:
            if cell["cell_type"] == "code":
                compile("".join(cell["source"]), "<notebook>", "exec")
                self.assertEqual(cell["outputs"], [])
                self.assertIsNone(cell["execution_count"])

    def test_embedded_modules_match_source(self):
        notebook = json.loads((ROOT / "notebooks/pencarian_foto.ipynb").read_text(encoding="utf-8"))
        sources = None
        for cell in notebook["cells"]:
            if cell["cell_type"] != "code":
                continue
            tree = ast.parse("".join(cell["source"]))
            for node in tree.body:
                if isinstance(node, ast.Assign) and any(
                    isinstance(t, ast.Name) and t.id == "sources" for t in node.targets
                ):
                    sources = ast.literal_eval(node.value)
        self.assertIsNotNone(sources)
        expected = {p.relative_to(ROOT / "src").as_posix(): p.read_text(encoding="utf-8")
                    for p in (ROOT / "src/pencarian_foto").glob("*.py")}
        self.assertEqual(sources, expected)


if __name__ == "__main__":
    unittest.main()
