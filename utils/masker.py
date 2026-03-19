#!/usr/bin/env python3
"""
Content Masker

Applies redaction to sensitive content based on findings and policy mode.
Supports both text and image masking.
"""

import re
from typing import List, Dict, Any
from pathlib import Path
from dataclasses import dataclass

from .detector import Finding


@dataclass
class MaskResult:
    """Result of masking operation."""
    original: str
    masked: str
    findings_applied: List[Dict[str, Any]]
    summary: Dict[str, int]


class TextMasker:
    """Masks sensitive content in text."""

    MASK_PATTERNS = {
        "P0": "***",  # Strong masking for critical
        "P1": "[REDACTED]",  # Clear masking for high
        "P2": "[FOUND]"  # Subtle for medium
    }

    def __init__(self, mode: str = "strict", auto_mask: bool = True):
        """
        Initialize masker with policy settings.

        Args:
            mode: Security policy (strict, balanced, relaxed)
            auto_mask: Whether to automatically apply masking
        """
        self.mode = mode
        self.auto_mask = auto_mask
        self.policy = self._get_policy()

    def _get_policy(self) -> Dict[str, str]:
        """Get masking action for each level based on mode."""
        policies = {
            "strict": {"P0": "mask", "P1": "mask", "P2": "warn"},
            "balanced": {"P0": "mask", "P1": "warn", "P2": "warn"},
            "relaxed": {"P0": "mask", "P1": "warn", "P2": "ignore"}
        }
        return policies.get(self.mode, policies["strict"])

    def mask_text(self, text: str, findings: List[Finding]) -> MaskResult:
        """
        Apply masking to text based on findings.

        Args:
            text: Original text content
            findings: List of detected sensitive items

        Returns:
            MaskResult with masked text and applied findings
        """
        # Update actions based on policy
        applied_findings = []
        for finding in findings:
            finding.action = self._get_action_for_level(finding.level)
            if finding.action in ["mask", "warn"]:
                applied_findings.append({
                    "type": finding.type,
                    "level": finding.level,
                    "action": finding.action,
                    "original": finding.original,
                    "location": finding.location,
                    "why": finding.why
                })

        # Apply masking (process in reverse order to preserve positions)
        masked_text = text
        findings_sorted = sorted(
            [f for f in findings if f.action == "mask"],
            key=lambda f: (f.location['line'], f.location['start']),
            reverse=True
        )

        lines = masked_text.split('\n')
        for finding in findings_sorted:
            line_num = finding.location['line'] - 1  # Convert to 0-indexed
            if 0 <= line_num < len(lines):
                line = lines[line_num]
                start = finding.location['start']
                end = finding.location['end']

                # Apply mask
                mask_char = self.MASK_PATTERNS.get(finding.level, "***")
                masked_line = line[:start] + mask_char + line[end:]
                lines[line_num] = masked_line

        masked_text = '\n'.join(lines)

        # Generate summary
        summary = {"P0": 0, "P1": 0, "P2": 0}
        for f in applied_findings:
            if f["action"] in ["mask", "warn"]:
                summary[f["level"]] = summary.get(f["level"], 0) + 1

        return MaskResult(
            original=text,
            masked=masked_text,
            findings_applied=applied_findings,
            summary=summary
        )

    def _get_action_for_level(self, level: str) -> str:
        """Determine action for a risk level."""
        action = self.policy.get(level, "warn")
        if not self.auto_mask and action == "mask" and level != "P0":
            action = "warn"  # Only P0 is forced when auto_mask is False
        return action


class ImageMasker:
    """Masks sensitive content in images using OCR coordinates."""

    def __init__(self, mode: str = "strict", auto_mask: bool = True):
        self.mode = mode
        self.auto_mask = auto_mask
        self.policy = self._get_policy()

    def _get_policy(self) -> Dict[str, str]:
        policies = {
            "strict": {"P0": "mask", "P1": "mask", "P2": "warn"},
            "balanced": {"P0": "mask", "P1": "warn", "P2": "warn"},
            "relaxed": {"P0": "mask", "P1": "warn", "P2": "ignore"}
        }
        return policies.get(self.mode, policies["strict"])

    def mask_image(self, image_path: str, findings: List[Finding], output_path: str):
        """
        Apply masking to image based on OCR bounding boxes.

        Args:
            image_path: Path to original image
            findings: List of findings with bbox coordinates
            output_path: Path to save masked image

        Note:
            This is a placeholder for image processing.
            Full implementation requires PIL/Pillow and pytesseract.
        """
        # Placeholder for image masking logic
        # In full implementation:
        # 1. Load image with PIL
        # 2. For each finding with bbox:
        #    - Draw black/red rectangle over bbox
        #    - Or apply blur filter to bbox region
        # 3. Save to output_path

        findings_to_mask = [
            f for f in findings
            if self._get_action_for_level(f.level) == "mask" and 'bbox' in f.location
        ]

        # For now, just record what would be masked
        with open(output_path, 'w') as f:
            f.write(f"IMAGE MASKING PLACEHOLDER\n")
            f.write(f"Original: {image_path}\n")
            f.write(f"Findings to mask: {len(findings_to_mask)}\n")
            for finding in findings_to_mask:
                f.write(f"  - [{finding.level}] {finding.type} at {finding.location.get('bbox')}\n")

    def _get_action_for_level(self, level: str) -> str:
        action = self.policy.get(level, "warn")
        if not self.auto_mask and action == "mask" and level != "P0":
            action = "warn"
        return action


def main():
    """Test the masker with sample input."""
    from detector import SensitiveDetector

    detector = SensitiveDetector()
    masker = TextMasker(mode="strict", auto_mask=True)

    sample = """
    API Key: sk-ant-api123-456-789-abcdef
    Email: user@example.com
    Config at: /root/.openclaw/config.yaml
    """

    findings = detector.scan_text(sample)
    result = masker.mask_text(sample, findings)

    print("ORIGINAL:")
    print(result.original)
    print("\nMASKED:")
    print(result.masked)
    print(f"\nSUMMARY: {result.summary}")


if __name__ == "__main__":
    main()
