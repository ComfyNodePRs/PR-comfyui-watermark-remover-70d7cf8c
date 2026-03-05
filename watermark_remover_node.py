"""
ComfyUI Node: Watermark Sentence Remover
Loads all .txt files from an input folder, removes any sentence containing
the word "Watermark", and saves the cleaned files to an output folder.
"""

import os
import re
import glob
from pathlib import Path


class WatermarkRemoverNode:
    """
    A ComfyUI node that processes all .txt files from a specified input folder,
    removes sentences containing the word 'Watermark', and saves the results
    to a specified output folder with the original filenames.
    """

    CATEGORY = "text/processing"
    FUNCTION = "process_files"
    RETURN_TYPES = ("STRING", "INT", "INT")
    RETURN_NAMES = ("status_message", "files_processed", "sentences_removed")
    OUTPUT_NODE = True

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "input_folder": (
                    "STRING",
                    {
                        "default": "",
                        "multiline": False,
                        "placeholder": "Path to input folder with .txt files",
                    },
                ),
                "output_folder": (
                    "STRING",
                    {
                        "default": "",
                        "multiline": False,
                        "placeholder": "Path to output folder for cleaned .txt files",
                    },
                ),
            },
            "optional": {
                "dry_run": (
                    "BOOLEAN",
                    {
                        "default": False,
                        "label_on": "Dry Run (no files written)",
                        "label_off": "Normal Run (files written)",
                    },
                ),
                "case_sensitive": (
                    "BOOLEAN",
                    {
                        "default": False,
                        "label_on": "Case Sensitive",
                        "label_off": "Case Insensitive",
                    },
                ),
            },
        }

    def remove_watermark_sentences(
        self, text: str, case_sensitive: bool = False
    ) -> tuple[str, int]:
        """
        Remove all sentences containing the word 'Watermark' from the text.

        Sentences are defined as ending with a period '.'.
        Periods inside URLs (e.g. www.femjoy.com) are ignored so that
        a URL within a watermark sentence does not cause the sentence
        to be split prematurely.
        Returns the cleaned text and the count of removed sentences.
        """
        # Temporarily replace dots that are surrounded by word characters
        # (letters/digits) so URL dots like .com or www. are not treated
        # as sentence terminators.
        PLACEHOLDER = "\x00"  # null byte – never appears in normal text
        url_dot = re.compile(r'(?<=[a-zA-Z0-9])\.(?=[a-zA-Z0-9])')
        protected = url_dot.sub(PLACEHOLDER, text)

        # Split into sentences on '. ' or '.' at end of string
        segments = re.split(r"(\.\s*)", protected)

        sentences = []
        current = ""
        for segment in segments:
            current += segment
            if re.match(r"\.\s*$", segment):
                sentences.append(current)
                current = ""

        # Remaining text without a trailing period
        if current.strip():
            sentences.append(current)

        removed_count = 0
        cleaned_sentences = []

        flags = 0 if case_sensitive else re.IGNORECASE

        for sentence in sentences:
            if re.search(r"\bWatermark\b", sentence, flags):
                removed_count += 1
            else:
                cleaned_sentences.append(sentence)

        # Restore placeholder dots back to real dots
        cleaned_text = "".join(cleaned_sentences).replace(PLACEHOLDER, ".")

        # Clean up any double spaces or leading/trailing whitespace artifacts
        cleaned_text = re.sub(r"  +", " ", cleaned_text)
        cleaned_text = cleaned_text.strip()

        return cleaned_text, removed_count

    def process_files(
        self,
        input_folder: str,
        output_folder: str,
        dry_run: bool = False,
        case_sensitive: bool = False,
    ) -> tuple[str, int, int]:
        """
        Main processing function called by ComfyUI.

        Args:
            input_folder:  Path to folder containing source .txt files
            output_folder: Path to folder where cleaned files will be saved
            dry_run:       If True, no files are written (for testing)
            case_sensitive: If True, 'Watermark' match is case-sensitive

        Returns:
            Tuple of (status_message, files_processed_count, total_sentences_removed)
        """
        input_path = Path(input_folder.strip())
        output_path = Path(output_folder.strip())

        # --- Validate input folder ---
        if not input_folder.strip():
            return ("ERROR: Input folder path is empty.", 0, 0)

        if not input_path.exists():
            return (
                f"ERROR: Input folder does not exist: '{input_path}'",
                0,
                0,
            )

        if not input_path.is_dir():
            return (
                f"ERROR: Input path is not a folder: '{input_path}'",
                0,
                0,
            )

        # --- Validate / create output folder ---
        if not output_folder.strip():
            return ("ERROR: Output folder path is empty.", 0, 0)

        if not dry_run:
            try:
                output_path.mkdir(parents=True, exist_ok=True)
            except PermissionError as e:
                return (f"ERROR: Cannot create output folder: {e}", 0, 0)

        # --- Find all .txt files ---
        txt_files = sorted(input_path.glob("*.txt"))

        if not txt_files:
            return (
                f"WARNING: No .txt files found in '{input_path}'",
                0,
                0,
            )

        total_files_processed = 0
        total_sentences_removed = 0
        errors = []

        for txt_file in txt_files:
            try:
                # Read file (try UTF-8 first, fall back to latin-1)
                try:
                    content = txt_file.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    content = txt_file.read_text(encoding="latin-1")

                # Process: remove watermark sentences
                cleaned_content, removed = self.remove_watermark_sentences(
                    content, case_sensitive=case_sensitive
                )
                total_sentences_removed += removed

                # Write cleaned file to output folder (same filename)
                if not dry_run:
                    output_file = output_path / txt_file.name
                    output_file.write_text(cleaned_content, encoding="utf-8")

                total_files_processed += 1

            except Exception as e:
                errors.append(f"  - {txt_file.name}: {e}")

        # --- Build status message ---
        mode_label = "[DRY RUN] " if dry_run else ""
        status_lines = [
            f"{mode_label}Processing complete.",
            f"Input folder:  {input_path}",
            f"Output folder: {output_path}",
            f"Files processed:   {total_files_processed} / {len(txt_files)}",
            f"Sentences removed: {total_sentences_removed}",
        ]

        if errors:
            status_lines.append(f"Errors ({len(errors)}):")
            status_lines.extend(errors)

        status_message = "\n".join(status_lines)
        print(f"[WatermarkRemover] {status_message}")

        return (status_message, total_files_processed, total_sentences_removed)


# ---------------------------------------------------------------------------
# ComfyUI node registration
# ---------------------------------------------------------------------------

NODE_CLASS_MAPPINGS = {
    "WatermarkRemoverNode": WatermarkRemoverNode,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "WatermarkRemoverNode": "Watermark Sentence Remover 🧹",
}
