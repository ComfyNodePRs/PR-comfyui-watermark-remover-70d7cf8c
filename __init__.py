"""
ComfyUI Custom Node: Watermark Sentence Remover
================================================
Removes sentences containing the word "Watermark" from .txt files.

Installation:
    Copy this folder into ComfyUI/custom_nodes/ and restart ComfyUI.
"""

from .watermark_remover_node import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]
