#!/usr/bin/env python3
"""
Image Preprocessing Module

Improves OCR accuracy by preprocessing images before text extraction.
Handles dark themes, low contrast, and other common issues.
"""

from typing import Tuple, Optional
from pathlib import Path

try:
    from PIL import Image, ImageEnhance, ImageFilter
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


class ImagePreprocessor:
    """Preprocesses images to improve OCR accuracy."""

    def __init__(self):
        if not PIL_AVAILABLE:
            raise ImportError("Pillow is required for image preprocessing")

    def preprocess_for_ocr(
        self,
        image_path: str,
        output_path: Optional[str] = None
    ) -> str:
        """
        Preprocess image for better OCR results.

        Args:
            image_path: Path to original image
            output_path: Path to save preprocessed image (optional)

        Returns:
            Path to preprocessed image
        """
        # Load image
        img = Image.open(image_path)

        # Convert to RGB if necessary
        if img.mode != 'RGB':
            img = img.convert('RGB')

        # Detect if image is dark theme
        is_dark = self._is_dark_theme(img)

        # Apply preprocessing based on theme
        if is_dark:
            # For dark themes: invert colors
            img = self._invert_colors(img)
            # Also enhance contrast after inversion
            img = self._enhance_contrast(img, factor=1.5)
        else:
            # For light themes: enhance contrast
            img = self._enhance_contrast(img, factor=2.0)

        # Apply additional enhancements
        img = self._sharpen(img)
        # Skip noise removal for code screenshots to preserve text clarity
        # img = self._remove_noise(img)

        # Increase brightness slightly for better OCR
        img = self._increase_brightness(img, factor=1.1)

        # Save preprocessed image
        if output_path is None:
            import os
            base, ext = os.path.splitext(image_path)
            output_path = f"{base}_pre{ext}"

        img.save(output_path)
        return output_path

    def _is_dark_theme(self, img: Image.Image) -> bool:
        """Detect if image has dark background using multiple methods."""
        width, height = img.size

        # Sample from multiple regions (corners and center)
        sample_regions = [
            (50, 50, 100, 100),           # Top-left
            (width - 150, 50, 100, 100),  # Top-right
            (50, height - 150, 100, 100), # Bottom-left
            (width // 2 - 50, height // 2 - 50, 100, 100),  # Center
        ]

        total_brightness = 0
        sample_count = 0

        for x1, y1, x2, y2 in sample_regions:
            try:
                region = img.crop((x1, y1, x1 + x2, y1 + y2))
                pixels = list(region.getdata())
                # Calculate average brightness for this region
                region_brightness = sum(sum(pixel[:3]) for pixel in pixels) / len(pixels) / 3
                total_brightness += region_brightness
                sample_count += 1
            except:
                continue

        if sample_count == 0:
            return False

        avg_brightness = total_brightness / sample_count

        # Lower threshold for dark theme detection
        # Many "dark" themes actually have brightness around 90-110
        return avg_brightness < 110

    def _invert_colors(self, img: Image.Image) -> Image.Image:
        """Invert image colors (for dark themes)."""
        return Image.eval(img, lambda x: 255 - x)

    def _enhance_contrast(self, img: Image.Image, factor: float = 2.0) -> Image.Image:
        """Enhance image contrast."""
        enhancer = ImageEnhance.Contrast(img)
        return enhancer.enhance(factor)

    def _sharpen(self, img: Image.Image) -> Image.Image:
        """Sharpen image."""
        return img.filter(ImageFilter.SHARPEN)

    def _increase_brightness(self, img: Image.Image, factor: float = 1.1) -> Image.Image:
        """Increase image brightness slightly."""
        enhancer = ImageEnhance.Brightness(img)
        return enhancer.enhance(factor)

    def _remove_noise(self, img: Image.Image) -> Image.Image:
        """Remove noise using median filter."""
        return img.filter(ImageFilter.MedianFilter(size=3))

    def resize_for_ocr(
        self,
        image_path: str,
        scale_factor: float = 2.0,
        output_path: Optional[str] = None
    ) -> str:
        """
        Resize image to improve OCR accuracy.

        Larger images often yield better OCR results.

        Args:
            image_path: Path to original image
            scale_factor: Factor to scale up (default 2x)
            output_path: Path to save resized image

        Returns:
            Path to resized image
        """
        img = Image.open(image_path)

        # Calculate new size
        new_width = int(img.width * scale_factor)
        new_height = int(img.height * scale_factor)

        # Resize using LANZCOS for quality
        resized = img.resize((new_width, new_height), Image.LANCZOS)

        # Save resized image
        if output_path is None:
            output_path = image_path.replace('.png', '_resized.png').replace('.jpg', '_resized.png')

        resized.save(output_path)
        return output_path


def preprocess_image(image_path: str) -> str:
    """
    Convenience function to preprocess image for OCR.

    Args:
        image_path: Path to original image

    Returns:
        Path to preprocessed image
    """
    preprocessor = ImagePreprocessor()

    # First resize
    resized_path = preprocessor.resize_for_ocr(image_path, scale_factor=2.0)

    # Then preprocess
    preprocessed_path = preprocessor.preprocess_for_ocr(resized_path)

    return preprocessed_path


if __name__ == "__main__":
    # Test preprocessing
    import sys
    if len(sys.argv) > 1:
        result = preprocess_image(sys.argv[1])
        print(f"Preprocessed image saved to: {result}")
    else:
        print("Usage: python preprocess.py <image_path>")
