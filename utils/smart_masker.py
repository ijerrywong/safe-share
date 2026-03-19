#!/usr/bin/env python3
"""
Smart Image Masker - Line and Block Based Masking

Uses intelligent line-by-line or block-based masking instead of
precise text coordinates for better coverage.
"""

from typing import List, Dict, Tuple, Set
from dataclasses import dataclass
from collections import defaultdict

try:
    from PIL import Image, ImageDraw
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

from .detector import Finding


@dataclass
class TextLine:
    """A line of text with its vertical position."""
    y_start: int
    y_end: int
    findings: List[Finding]

    @property
    def has_sensitive_content(self) -> bool:
        return len(self.findings) > 0

    @property
    def max_risk_level(self) -> str:
        if not self.findings:
            return "P2"
        levels = {"P0": 3, "P1": 2, "P2": 1}
        return max(self.findings, key=lambda f: levels.get(f.level, 0)).level


class SmartImageMasker:
    """
    Smart masker that uses line-by-line or block-based masking
    for better coverage of sensitive content.
    """

    def __init__(
        self,
        mode: str = "strict",
        auto_mask: bool = True,
        mask_style: str = "pixelate",
        mask_strategy: str = "line"  # 'line', 'block', or 'precise'
    ):
        """
        Initialize smart image masker.

        Args:
            mode: Security policy
            auto_mask: Auto-mask flag
            mask_style: pixelate, blur, black, red
            mask_strategy: line (mask entire lines), block (mask text blocks),
                          precise (mask exact text areas)
        """
        self.mode = mode
        self.auto_mask = auto_mask
        self.mask_style = mask_style
        self.mask_strategy = mask_strategy
        self.policy = self._get_policy()

        # Line grouping parameters
        self.line_tolerance = 15  # Pixels to consider text on same line
        self.block_tolerance = 30  # Pixels to consider lines in same block

    def _get_policy(self) -> Dict[str, str]:
        policies = {
            "strict": {"P0": "mask", "P1": "mask", "P2": "warn"},
            "balanced": {"P0": "mask", "P1": "warn", "P2": "warn"},
            "relaxed": {"P0": "mask", "P1": "warn", "P2": "ignore"}
        }
        return policies.get(self.mode, policies["strict"])

    def mask_image(
        self,
        image_path: str,
        findings: List[Finding],
        output_path: str
    ) -> Dict:
        """
        Apply smart masking to image.

        Args:
            image_path: Path to original image
            findings: List of findings with bbox coordinates
            output_path: Path to save masked image

        Returns:
            Dict with status and statistics
        """
        if not PIL_AVAILABLE:
            return {
                "status": "error",
                "message": "Pillow not installed"
            }

        # Load image
        try:
            image = Image.open(image_path).convert("RGB")
        except Exception as e:
            return {
                "status": "error",
                "message": f"Failed to load image: {e}"
            }

        # Filter findings to mask
        findings_to_mask = [
            f for f in findings
            if self._get_action_for_level(f.level) == "mask"
            and 'bbox' in f.location
        ]

        if not findings_to_mask:
            image.save(output_path)
            return {
                "status": "success",
                "masked": 0,
                "message": "No sensitive content found"
            }

        # Apply masking based on strategy
        if self.mask_strategy == "line":
            masked_count = self._mask_by_lines(image, findings_to_mask)
        elif self.mask_strategy == "block":
            masked_count = self._mask_by_blocks(image, findings_to_mask)
        else:  # precise
            masked_count = self._mask_precise(image, findings_to_mask)

        # Save masked image
        image.save(output_path)

        return {
            "status": "success",
            "masked": masked_count,
            "output_path": output_path,
            "original_size": image.size,
            "findings_applied": len(findings_to_mask),
            "strategy": self.mask_strategy
        }

    def _mask_by_lines(self, image: Image.Image, findings: List[Finding]) -> int:
        """
        Mask entire lines that contain sensitive content.
        This is the most effective strategy for code screenshots.
        """
        width, height = image.size

        # Group findings by lines
        lines = self._group_findings_by_lines(findings)

        # Mask each line
        masked_count = 0
        for line in lines.values():
            if line.has_sensitive_content:
                # Expand line horizontally to cover full width
                self._apply_mask_to_region(
                    image,
                    0,  # left - full width
                    line.y_start,
                    width,  # right - full width
                    line.y_end,
                    line.max_risk_level
                )
                masked_count += 1

        return masked_count

    def _mask_by_blocks(self, image: Image.Image, findings: List[Finding]) -> int:
        """
        Mask text blocks (groups of nearby lines).
        """
        width, height = image.size

        # Group by lines first
        lines = self._group_findings_by_lines(findings)

        # Group lines into blocks
        blocks = self._group_lines_into_blocks(lines)

        # Mask each block
        masked_count = 0
        for block in blocks:
            # Find block boundaries
            y_min = min(line.y_start for line in block)
            y_max = max(line.y_end for line in block)

            # Get max risk level in block
            max_level = "P2"
            for line in block:
                if line.has_sensitive_content:
                    levels = {"P0": 3, "P1": 2, "P2": 1}
                    if levels.get(line.max_risk_level, 0) > levels.get(max_level, 0):
                        max_level = line.max_risk_level

            # Mask the entire block
            self._apply_mask_to_region(
                image,
                0,  # Full width
                y_min,
                width,
                y_max,
                max_level
            )
            masked_count += 1

        return masked_count

    def _mask_precise(self, image: Image.Image, findings: List[Finding]) -> int:
        """
        Mask only the exact text regions (original strategy).
        """
        for finding in findings:
            try:
                bbox = finding.location['bbox']
                left = bbox['left'] - 20  # Expand horizontally
                top = bbox['top'] - 10     # Expand vertically
                right = bbox['left'] + bbox['width'] + 20
                bottom = bbox['top'] + bbox['height'] + 10

                self._apply_mask_to_region(
                    image,
                    max(0, left),
                    max(0, top),
                    min(image.width, right),
                    min(image.height, bottom),
                    finding.level
                )
            except:
                continue

        return len(findings)

    def _group_findings_by_lines(self, findings: List[Finding]) -> Dict[int, TextLine]:
        """Group findings that are on the same line."""
        lines = {}

        for finding in findings:
            try:
                bbox = finding.location['bbox']
                y = bbox['top']
                height = bbox['height']

                # Check if this y position matches an existing line
                found_line = False
                for line_id, line in list(lines.items()):
                    if abs(line.y_start - y) < self.line_tolerance:
                        # Add to existing line
                        line.findings.append(finding)
                        # Extend line boundaries if needed
                        line.y_start = min(line.y_start, y)
                        line.y_end = max(line.y_end, y + height)
                        found_line = True
                        break

                if not found_line:
                    # Create new line
                    line_id = len(lines)
                    lines[line_id] = TextLine(
                        y_start=y,
                        y_end=y + height,
                        findings=[finding]
                    )
            except:
                continue

        return lines

    def _group_lines_into_blocks(self, lines: Dict[int, TextLine]) -> List[List[TextLine]]:
        """Group nearby lines into blocks."""
        if not lines:
            return []

        # Sort lines by y position
        sorted_lines = sorted(lines.values(), key=lambda l: l.y_start)

        blocks = []
        current_block = [sorted_lines[0]]

        for line in sorted_lines[1:]:
            # Check if this line is close to the last line in current block
            last_line = current_block[-1]
            if line.y_start - last_line.y_end < self.block_tolerance:
                current_block.append(line)
            else:
                blocks.append(current_block)
                current_block = [line]

        blocks.append(current_block)
        return blocks

    def _apply_mask_to_region(
        self,
        image: Image.Image,
        left: int,
        top: int,
        right: int,
        bottom: int,
        level: str
    ):
        """Apply mask to a rectangular region."""
        if self.mask_style == "pixelate":
            self._pixelate_region(image, left, top, right, bottom)
        elif self.mask_style == "black":
            draw = ImageDraw.Draw(image)
            draw.rectangle([left, top, right, bottom], fill=(0, 0, 0))
        elif self.mask_style == "red":
            draw = ImageDraw.Draw(image)
            draw.rectangle([left, top, right, bottom], fill=(255, 0, 0))
        elif self.mask_style == "blur":
            self._blur_region(image, left, top, right, bottom)

    def _pixelate_region(
        self,
        image: Image.Image,
        left: int,
        top: int,
        right: int,
        bottom: int,
        scale: int = 12
    ):
        """Apply pixelation to a region."""
        region = image.crop((left, top, right, bottom))

        # Scale down and up
        small_w = max(1, region.width // scale)
        small_h = max(1, region.height // scale)
        small = region.resize((small_w, small_h), Image.NEAREST)
        pixelated = small.resize(region.size, Image.NEAREST)

        image.paste(pixelated, (left, top))

    def _blur_region(
        self,
        image: Image.Image,
        left: int,
        top: int,
        right: int,
        bottom: int
    ):
        """Apply blur to a region."""
        from PIL import ImageFilter
        region = image.crop((left, top, right, bottom))
        blurred = region.filter(ImageFilter.GaussianBlur(radius=15))
        image.paste(blurred, (left, top))

    def _get_action_for_level(self, level: str) -> str:
        """Get action for risk level."""
        action = self.policy.get(level, "warn")
        if not self.auto_mask and action == "mask" and level != "P0":
            action = "warn"
        return action
