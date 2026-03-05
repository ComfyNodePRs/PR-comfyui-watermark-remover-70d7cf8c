"""
Unit tests for WatermarkRemoverNode
Run with: python -m pytest tests/ -v
"""

import os
import sys
import tempfile
import pytest
from pathlib import Path

# Allow import from parent directory
sys.path.insert(0, str(Path(__file__).parent.parent))

from watermark_remover_node import WatermarkRemoverNode


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_node() -> WatermarkRemoverNode:
    return WatermarkRemoverNode()


def write_txt(folder: Path, filename: str, content: str) -> Path:
    p = folder / filename
    p.write_text(content, encoding="utf-8")
    return p


# ---------------------------------------------------------------------------
# Tests: remove_watermark_sentences
# ---------------------------------------------------------------------------

class TestRemoveWatermarkSentences:

    def test_removes_sentence_with_watermark(self):
        node = make_node()
        text = "This is a normal sentence. This has a Watermark inside. Another clean sentence."
        result, count = node.remove_watermark_sentences(text)
        assert "Watermark" not in result
        assert count == 1
        assert "normal sentence" in result
        assert "clean sentence" in result

    def test_no_watermark_unchanged(self):
        node = make_node()
        text = "Hello world. This is fine. All good here."
        result, count = node.remove_watermark_sentences(text)
        assert count == 0
        assert "Hello world" in result

    def test_multiple_watermark_sentences(self):
        node = make_node()
        text = (
            "Clean sentence one. "
            "Watermark appears here. "
            "Clean sentence two. "
            "Another Watermark sentence. "
            "Final clean sentence."
        )
        result, count = node.remove_watermark_sentences(text)
        assert count == 2
        assert "Watermark" not in result
        assert "Clean sentence one" in result
        assert "Clean sentence two" in result
        assert "Final clean sentence" in result

    def test_case_insensitive_default(self):
        node = make_node()
        text = "Normal text. watermark in lowercase. Done."
        result, count = node.remove_watermark_sentences(text, case_sensitive=False)
        assert count == 1
        assert "watermark" not in result.lower()

    def test_case_sensitive_preserves_lowercase(self):
        node = make_node()
        text = "Normal text. watermark in lowercase. Done."
        result, count = node.remove_watermark_sentences(text, case_sensitive=True)
        # 'watermark' (lowercase) should NOT be removed when case_sensitive=True
        # because the pattern looks for 'Watermark' with capital W
        assert count == 0

    def test_case_sensitive_removes_exact(self):
        node = make_node()
        text = "Normal text. Watermark exact. Done."
        result, count = node.remove_watermark_sentences(text, case_sensitive=True)
        assert count == 1

    def test_empty_string(self):
        node = make_node()
        result, count = node.remove_watermark_sentences("")
        assert result == ""
        assert count == 0

    def test_only_watermark_sentence(self):
        node = make_node()
        text = "This sentence has a Watermark."
        result, count = node.remove_watermark_sentences(text)
        assert count == 1
        assert result.strip() == ""

    def test_watermark_as_word_boundary(self):
        """'WatermarkXYZ' should also be matched (contains 'Watermark')."""
        node = make_node()
        text = "Clean. This has WatermarkXYZ in it. Clean again."
        result, count = node.remove_watermark_sentences(text, case_sensitive=False)
        assert count == 1


# ---------------------------------------------------------------------------
# Tests: process_files (integration)
# ---------------------------------------------------------------------------

class TestProcessFiles:

    def test_processes_files_and_writes_output(self, tmp_path):
        node = make_node()
        input_dir = tmp_path / "input"
        output_dir = tmp_path / "output"
        input_dir.mkdir()

        write_txt(input_dir, "file1.txt", "Hello world. This has a Watermark. Done.")
        write_txt(input_dir, "file2.txt", "No marks here. Just clean text.")

        msg, processed, removed = node.process_files(
            str(input_dir), str(output_dir)
        )

        assert processed == 2
        assert removed == 1
        assert (output_dir / "file1.txt").exists()
        assert (output_dir / "file2.txt").exists()
        assert "Watermark" not in (output_dir / "file1.txt").read_text()
        assert "clean text" in (output_dir / "file2.txt").read_text()

    def test_preserves_original_filenames(self, tmp_path):
        node = make_node()
        input_dir = tmp_path / "in"
        output_dir = tmp_path / "out"
        input_dir.mkdir()

        filenames = ["alpha.txt", "beta.txt", "gamma.txt"]
        for fn in filenames:
            write_txt(input_dir, fn, "Normal sentence. Watermark here. End.")

        node.process_files(str(input_dir), str(output_dir))

        for fn in filenames:
            assert (output_dir / fn).exists(), f"Missing: {fn}"

    def test_dry_run_does_not_write_files(self, tmp_path):
        node = make_node()
        input_dir = tmp_path / "in"
        output_dir = tmp_path / "out"
        input_dir.mkdir()

        write_txt(input_dir, "test.txt", "Hello. Watermark. Bye.")

        msg, processed, removed = node.process_files(
            str(input_dir), str(output_dir), dry_run=True
        )

        assert processed == 1
        assert not output_dir.exists() or not (output_dir / "test.txt").exists()
        assert "DRY RUN" in msg

    def test_empty_input_folder(self, tmp_path):
        node = make_node()
        input_dir = tmp_path / "empty"
        output_dir = tmp_path / "out"
        input_dir.mkdir()

        msg, processed, removed = node.process_files(str(input_dir), str(output_dir))
        assert processed == 0
        assert "WARNING" in msg or "No .txt" in msg

    def test_nonexistent_input_folder(self, tmp_path):
        node = make_node()
        msg, processed, removed = node.process_files(
            str(tmp_path / "nonexistent"), str(tmp_path / "out")
        )
        assert "ERROR" in msg
        assert processed == 0

    def test_empty_input_path_string(self, tmp_path):
        node = make_node()
        msg, processed, removed = node.process_files("", str(tmp_path / "out"))
        assert "ERROR" in msg

    def test_empty_output_path_string(self, tmp_path):
        node = make_node()
        input_dir = tmp_path / "in"
        input_dir.mkdir()
        write_txt(input_dir, "a.txt", "Text.")
        msg, processed, removed = node.process_files(str(input_dir), "")
        assert "ERROR" in msg

    def test_creates_output_folder_if_missing(self, tmp_path):
        node = make_node()
        input_dir = tmp_path / "in"
        output_dir = tmp_path / "deep" / "nested" / "out"
        input_dir.mkdir()
        write_txt(input_dir, "x.txt", "Clean text.")

        node.process_files(str(input_dir), str(output_dir))
        assert output_dir.exists()
