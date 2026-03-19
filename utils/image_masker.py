#!/usr/bin/env python3
"""
Image Masking Module - Improved Version

Applies pixelation/masking to images using PIL/Pillow.
Improved coordinate mapping and larger expansion areas.
"""

from typing import List, Dict, Tuple
from dataclasses import dataclass

try:
    from PIL import Image, ImageDraw, ImageFilter
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

from .detector import Finding


@dataclass
class BoundingBox:
    """Bounding box for masking with proper coordinate handling."""
    left: int
    top: int
    right: int
    bottom: int

    @classmethod
    def from_tesseract(cls, bbox: Dict) -> 'BoundingBox':
        """Create from tesseract bbox format."""
        return cls(
            left=int(bbox['left']),
            top=int(bbox['top']),
            right=int(bbox['left']) + int(bbox['width']),
            bottom=int(bbox['top']) + int(bbox['height'])
        )

    @property
    def width(self) -> int:
        return self.right - self.left

    @property
    def height(self) -> int:
        return self.bottom - self.top

    def expand(self, padding: int = 10, expand_horizontal: int = 0, expand_vertical: int = 0) -> 'BoundingBox':
        """
        Expand bounding box by padding pixels.

        Args:
            padding: General padding
            expand_horizontal: Additional horizontal expansion
            expand_vertical: Additional vertical expansion
        """
        h_pad = padding + expand_horizontal
        v_pad = padding + expand_vertical

        return BoundingBox(
            left=max(0, self.left - h_pad),
            top=max(0, self.top - v_pad),
            right=self.right + h_pad,
            bottom=self.bottom + v_pad
        )

    def merge(self, other: 'BoundingBox') -> 'BoundingBox':
        """Merge two overlapping or nearby bounding boxes."""
        return BoundingBox(
            left=min(self.left, other.left),
            top=min(self.top, other.top),
            right=max(self.right, other.right),
            bottom=max(self.bottom, other.bottom)
        )

    def overlaps(self, other: 'BoundingBox', threshold: int = 20) -> bool:
        """Check if two boxes overlap or are within threshold distance."""
        return not (
            self.right + threshold < other.left or
            other.right + threshold < self.left or
            self.bottom + threshold < other.top or
            other.bottom + threshold < self.top
        )


class ImageMasker:
    """Masks sensitive content in images using pixelation."""

    def __init__(
        self,
        mode: str = "strict",
        auto_mask: bool = True,
        mask_style: str = "pixelate",
        expand_padding: int = 15,  # Increased from 5
        expand_horizontal: int = 20,  # Additional horizontal expansion
        expand_vertical: int = 10  # Additional vertical expansion
    ):
        """
        Initialize image masker.

        Args:
            mode: Security policy (strict, balanced, relaxed)
            auto_mask: Whether to automatically apply masking
            mask_style: Masking style (pixelate, blur, black, red)
            expand_padding: Base padding in pixels
            expand_horizontal: Additional horizontal expansion
            expand_vertical: Additional vertical expansion
        """
        self.mode = mode
        self.auto_mask = auto_mask
        self.mask_style = mask_style
        self.expand_padding = expand_padding
        self.expand_horizontal = expand_horizontal
        self.expand_vertical = expand_vertical
        self.policy = self._get_policy()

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
        Apply masking to image based on findings.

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
                "message": "Pillow not installed. Cannot process images."
            }

        # Load image
        try:
            image = Image.open(image_path).convert("RGB")
        except Exception as e:
            return {
                "status": "error",
                "message": f"Failed to load image: {e}"
            }

        # Filter findings that should be masked and have bbox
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

        # Convert findings to bounding boxes with expansion
        boxes = []
        for finding in findings_to_mask:
            try:
                bbox_data = finding.location['bbox']
                box = BoundingBox.from_tesseract(bbox_data).expand(
                    padding=self.expand_padding,
                    expand_horizontal=self.expand_horizontal,
                    expand_vertical=self.expand_vertical
                )
                boxes.append((box, finding.level, finding.type))
            except (KeyError, ValueError, TypeError):
                continue

        if not boxes:
            image.save(output_path)
            return {
                "status": "success",
                "masked": 0,
                "message": "No valid bounding boxes found"
            }

        # Merge overlapping boxes
        boxes = self._merge_boxes(boxes)

        # Apply masking
        for box, level, ftype in boxes:
            # Ensure box is within image bounds
            box = self._clamp_to_image(box, image.size)

            if self.mask_style == "pixelate":
                self._apply_pixelate(image, box)
            elif self.mask_style == "black":
                self._apply_solid_color(image, box, (0, 0, 0))
            elif self.mask_style == "red":
                self._apply_solid_color(image, box, (255, 0, 0))
            elif self.mask_style == "blur":
                self._apply_blur(image, box)

        # Save masked image
        image.save(output_path)

        return {
            "status": "success",
            "masked": len(boxes),
            "output_path": output_path,
            "original_size": image.size,
            "findings_applied": len(findings_to_mask)
        }

    def _clamp_to_image(self, box: BoundingBox, image_size: Tuple[int, int]) -> BoundingBox:
        """Ensure bounding box is within image bounds."""
        width, height = image_size
        return BoundingBox(
            left=max(0, min(box.left, width)),
            top=max(0, min(box.top, height)),
            right=max(0, min(box.right, width)),
            bottom=max(0, min(box.bottom, height))
        )

    def _merge_boxes(
        self,
        boxes: List[Tuple[BoundingBox, str, str]]
    ) -> List[Tuple[BoundingBox, str, str]]:
        """Merge overlapping or nearby bounding boxes."""
        if not boxes:
            return []

        # Sort by top-left position
        sorted_boxes = sorted(boxes, key=lambda x: (x[0].top, x[0].left))

        merged = [sorted_boxes[0]]

        for box, level, ftype in sorted_boxes[1:]:
            last_box, last_level, last_ftype = merged[-1]

            # Check if boxes overlap or are very close
            if box.overlaps(last_box, threshold=15):
                # Merge boxes
                merged_box = last_box.merge(box)
                merged_level = max(level, last_level, key=lambda x: {"P0": 3, "P1": 2, "P2": 1}.get(x, 0))
                merged[-1] = (merged_box, merged_level, ftype)
            else:
                merged.append((box, level, ftype))

        return merged

    def _apply_pixelate(self, image: Image.Image, box: BoundingBox, scale: int = 10):
        """
        Apply pixelation effect to bbox region.
        Using larger scale for better coverage.
        """
        # Extract region
        region = image.crop((box.left, box.top, box.right, box.bottom))

        # Scale down and up
        small_size = (
            max(1, region.width // scale),
            max(1, region.height // scale)
        )
        small = region.resize(small_size, Image.NEAREST)
        pixelated = small.resize(region.size, Image.NEAREST)

        # Paste back
        image.paste(pixelated, (box.left, box.top))

    def _apply_blur(self, image: Image.Image, box: BoundingBox):
        """Apply gaussian blur to bbox region."""
        region = image.crop((box.left, box.top, box.right, box.bottom))
        blurred = region.filter(ImageFilter.GaussianBlur(radius=12))
        image.paste(blurred, (box.left, box.top))

    def _apply_solid_color(self, image: Image.Image, box: BoundingBox, color: Tuple[int, int, int]):
        """Apply solid color bar."""
        draw = ImageDraw.Draw(image)
        draw.rectangle(
            [box.left, box.top, box.right, box.bottom],
            fill=color
        )

    def _get_action_for_level(self, level: str) -> str:
        """Get action for risk level."""
        action = self.policy.get(level, "warn")
        if not self.auto_mask and action == "mask" and level != "P0":
            action = "warn"
        return action


def main():
    """Test image masking."""
    print("Image masker module loaded.")
    if PIL_AVAILABLE:
        print("✓ Pillow available - image masking enabled")
        print("✓ Default style: pixelate (mosaic)")
        print("✓ Expansion: 15px base + 20px horizontal + 10px vertical")
    else:
        print("✗ Pillow not available")


if __name__ == "__main__":
    main()
