#!/usr/bin/env python3
"""
OCR Module for Image Text Extraction - Improved with Preprocessing

Extracts text and bounding box coordinates from images
using pytesseract and PIL/Pillow with preprocessing.
"""

import subprocess
import json
import re
from pathlib import Path
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


@dataclass
class OCRResult:
    """Result from OCR processing."""
    text: str
    blocks: List[Dict]
    confidence: float
    original_size: Tuple[int, int]
    preprocessed: bool = False


class OCREngine:
    """OCR engine for extracting text from images."""

    def __init__(self, use_preprocessing: bool = True):
        self.available = self._check_tesseract()
        self.use_preprocessing = use_preprocessing

        # Import preprocessor if available
        if use_preprocessing:
            try:
                from .preprocess import ImagePreprocessor
                self.preprocessor = ImagePreprocessor()
            except ImportError:
                self.preprocessor = None
        else:
            self.preprocessor = None

    def _check_tesseract(self) -> bool:
        """Check if tesseract is available."""
        try:
            result = subprocess.run(
                ['tesseract', '--version'],
                capture_output=True,
                text=True,
                errors='ignore'
            )
            return result.returncode == 0
        except FileNotFoundError:
            return False

    def extract_text(self, image_path: str) -> OCRResult:
        """
        Extract text with bounding boxes from image.

        Args:
            image_path: Path to image file

        Returns:
            OCRResult with text and block information
        """
        if not self.available:
            return OCRResult(
                text="",
                blocks=[],
                confidence=0.0,
                original_size=(0, 0)
            )

        # Get original image size
        try:
            original_img = Image.open(image_path)
            original_size = original_img.size
        except:
            original_size = (0, 0)

        # Preprocess image if enabled
        processed_image_path = image_path
        preprocessed = False

        if self.preprocessor and self.use_preprocessing:
            try:
                # Create temp preprocessed image
                temp_path = image_path.replace('.png', '_pre.png')
                if Path(temp_path).exists():
                    Path(temp_path).unlink()

                # Resize for better OCR
                resized_path = self.preprocessor.resize_for_ocr(
                    image_path,
                    scale_factor=2.0,
                    output_path=temp_path
                )

                # Preprocess (invert dark themes, enhance contrast)
                processed_image_path = self.preprocessor.preprocess_for_ocr(
                    resized_path,
                    output_path=resized_path
                )
                preprocessed = True
            except Exception as e:
                # Fall back to original image if preprocessing fails
                processed_image_path = image_path
                preprocessed = False

        # Use tesseract with TSV format for coordinates
        output_base = f"/tmp/tess_{Path(image_path).stem}"

        result = subprocess.run([
            'tesseract',
            processed_image_path,
            output_base,
            '-l', 'eng',
            'tsv'
        ], capture_output=True, errors='ignore')

        # Read TSV output
        tsv_path = f"{output_base}.tsv"
        blocks = []

        try:
            with open(tsv_path, 'r', encoding='utf-8', errors='ignore') as f:
                lines = f.readlines()

            for line in lines[1:]:  # Skip header
                parts = line.strip().split('\t')
                if len(parts) >= 12:
                    try:
                        text = parts[11]
                        if not text.strip():
                            continue

                        # Get coordinates
                        left = int(float(parts[6]))
                        top = int(float(parts[7]))
                        width = int(float(parts[8]))
                        height = int(float(parts[9]))

                        # If image was preprocessed (resized 2x), scale down coordinates
                        if preprocessed:
                            left = left // 2
                            top = top // 2
                            width = width // 2
                            height = height // 2

                        block = {
                            'text': text,
                            'bbox': {
                                'left': left,
                                'top': top,
                                'width': width,
                                'height': height
                            },
                            'confidence': int(float(parts[10])) if parts[10].replace('.', '').isdigit() else 0,
                            'line_num': int(parts[1]) if parts[1].isdigit() else 0
                        }
                        blocks.append(block)
                    except (ValueError, IndexError):
                        continue

        except FileNotFoundError:
            blocks = []
        finally:
            # Cleanup temp files
            try:
                Path(tsv_path).unlink(missing_ok=True)
                if preprocessed:
                    Path(processed_image_path).unlink(missing_ok=True)
            except:
                pass

        # Get plain text
        try:
            text_result = subprocess.run([
                'tesseract', processed_image_path, 'stdout', '-l', 'eng'
            ], capture_output=True, text=True, errors='ignore')
            full_text = text_result.stdout
        except:
            full_text = ""

        # Calculate average confidence
        confidence = 0.0
        if blocks:
            confidence = sum(b['confidence'] for b in blocks) / len(blocks)

        return OCRResult(
            text=full_text,
            blocks=blocks,
            confidence=confidence,
            original_size=original_size,
            preprocessed=preprocessed
        )


def get_ocr_engine(use_preprocessing: bool = True) -> Optional[OCREngine]:
    """Get OCR engine with optional preprocessing."""
    engine = OCREngine(use_preprocessing=use_preprocessing)
    if not engine.available:
        print("⚠️  Warning: tesseract not found. Image scanning disabled.")
        print("   Install with: brew install tesseract")
        return None
    return engine
