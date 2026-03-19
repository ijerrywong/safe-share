#!/usr/bin/env python3
"""
Safe Share - Pre-Publish Security Gate

Main entry point for scanning and redacting sensitive information
from text and image content before public sharing.
"""

import sys
import argparse
import json
from pathlib import Path
from typing import Optional

# Add utils to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from utils.detector import SensitiveDetector, Finding
from utils.masker import TextMasker, MaskResult
from utils.smart_masker import SmartImageMasker
from utils.ocr import get_ocr_engine
from utils.reporter import save_reports


class SafeShareScanner:
    """Main scanner orchestrator."""

    def __init__(
        self,
        mode: str = "strict",
        auto_mask: bool = True,
        rules_path: Optional[str] = None
    ):
        """
        Initialize the scanner.

        Args:
            mode: Security policy (strict, balanced, relaxed)
            auto_mask: Whether to automatically apply masking
            rules_path: Path to custom rules YAML file
        """
        self.mode = mode
        self.auto_mask = auto_mask
        self.detector = SensitiveDetector(rules_path)
        self.text_masker = TextMasker(mode, auto_mask)
        # 使用智能打码器 - 整行打码策略，更适合代码截图
        self.image_masker = SmartImageMasker(
            mode=mode,
            auto_mask=auto_mask,
            mask_style="pixelate",
            mask_strategy="line"  # 整行打码，覆盖最彻底
        )
        # 禁用图像预处理（浅色主题不需要）
        self.ocr_engine = get_ocr_engine(use_preprocessing=False)

    def scan_text(
        self,
        text: str,
        source: str = "text_input"
    ) -> dict:
        """
        Scan text content for sensitive information.

        Args:
            text: Text content to scan
            source: Source description for reports

        Returns:
            Dict with masked text and report paths
        """
        # Step 1: Detect sensitive patterns
        findings = self.detector.scan_text(text)

        # Step 2: Apply masking
        mask_result: MaskResult = self.text_masker.mask_text(text, findings)

        # Step 3: Generate reports
        output_dir = Path(__file__).parent / "outputs"
        output_dir.mkdir(exist_ok=True)

        md_path, json_path = save_reports(
            findings,
            source,
            self.mode,
            output_dir,
            masked_output=mask_result.masked
        )

        # Save masked output
        redacted_path = output_dir / "redacted_output.txt"
        redacted_path.write_text(mask_result.masked, encoding='utf-8')

        return {
            "status": "success",
            "findings_count": len(findings),
            "summary": mask_result.summary,
            "redacted_output": str(redacted_path),
            "markdown_report": str(md_path),
            "json_report": str(json_path),
            "masked_text": mask_result.masked
        }

    def scan_file(self, file_path: str) -> dict:
        """
        Scan a file for sensitive information.

        Args:
            file_path: Path to file to scan

        Returns:
            Dict with scan results
        """
        path = Path(file_path)

        if not path.exists():
            return {"status": "error", "message": f"File not found: {file_path}"}

        # Determine file type and process
        if path.suffix.lower() in ['.png', '.jpg', '.jpeg', '.gif', '.bmp']:
            return self.scan_image(str(path))
        else:
            # Treat as text
            text = path.read_text(encoding='utf-8', errors='ignore')
            return self.scan_text(text, source=str(path))

    def scan_image(self, image_path: str) -> dict:
        """
        Scan an image for sensitive information.

        Args:
            image_path: Path to image file

        Returns:
            Dict with scan results including masked image path
        """
        if not self.ocr_engine:
            return {
                "status": "error",
                "message": "OCR engine not available. Install tesseract: brew install tesseract"
            }

        from pathlib import Path

        # Step 1: OCR extraction
        ocr_result = self.ocr_engine.extract_text(image_path)

        if not ocr_result.blocks:
            return {
                "status": "warning",
                "message": "No text detected in image"
            }

        # Step 2: Detect sensitive information in OCR text
        findings = []
        for block in ocr_result.blocks:
            text = block['text']
            bbox = block['bbox']

            # Check for sensitive patterns
            block_findings = self.detector.scan_text(text)

            # Add bbox coordinates to findings
            for finding in block_findings:
                finding.location['bbox'] = bbox
                finding.location['page'] = 1
                findings.append(finding)

        if not findings:
            return {
                "status": "success",
                "message": "No sensitive information detected",
                "findings_count": 0
            }

        # Step 3: Apply image masking
        output_dir = Path(__file__).parent / "outputs"
        output_dir.mkdir(exist_ok=True)

        input_path = Path(image_path)
        output_path = output_dir / f"redacted_{input_path.name}"

        mask_result = self.image_masker.mask_image(
            image_path,
            findings,
            str(output_path)
        )

        # Step 4: Generate reports
        summary = {"P0": 0, "P1": 0, "P2": 0}
        for f in findings:
            summary[f.level] = summary.get(f.level, 0) + 1

        md_path, json_path = save_reports(
            findings,
            str(image_path),
            self.mode,
            output_dir,
            masked_output=f"Masked image saved to: {output_path}"
        )

        return {
            "status": "success" if mask_result.get("status") == "success" else "error",
            "findings_count": len(findings),
            "summary": summary,
            "redacted_image": str(output_path),
            "markdown_report": str(md_path),
            "json_report": str(json_path),
            "ocr_confidence": ocr_result.confidence,
            "masking_result": mask_result
        }


def print_summary(result: dict, verbose: bool = False):
    """Print a summary of scan results."""
    if result.get("status") == "error":
        print(f"❌ Error: {result.get('message')}")
        return

    summary = result.get("summary", {})
    total = sum(summary.values())

    print(f"\n{'='*50}")
    print("🔒 Safe Share - Scan Summary")
    print(f"{'='*50}")
    print(f"Total Findings: {total}")

    for level in ["P0", "P1", "P2"]:
        count = summary.get(level, 0)
        if count > 0:
            icon = {"P0": "🚨", "P1": "⚠️", "P2": "ℹ️"}[level]
            print(f"  {icon} {level}: {count} items")

    # Display outputs based on type
    redacted_image = result.get('redacted_image')
    redacted_text = result.get('redacted_output')

    if redacted_image:
        print(f"\n🖼️  Redacted Image: {redacted_image}")
    if redacted_text:
        print(f"\n📄 Redacted Text: {redacted_text}")

    print(f"\n📋 Markdown Report: {result.get('markdown_report')}")
    print(f"📊 JSON Report: {result.get('json_report')}")

    if verbose and total > 0:
        print(f"\n⚠️  Review the reports before sharing!")


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Safe Share - Pre-publish security gate",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Scan text input
  %(prog)s --text "API_KEY=sk-ant-api03 placeholder@example placeholder"

  # Scan a file
  %(prog)s --file logs.txt

  # Scan in balanced mode
  %(prog)s --file config.txt --mode balanced

  # Scan without auto-masking
  %(prog)s --file secrets.txt --no-auto-mask

Modes:
  strict   - P0: force mask, P1: auto mask, P2: warn
  balanced - P0: force mask, P1: warn, P2: warn
  relaxed - P0: force mask, P1: warn, P2: ignore
        """
    )

    parser.add_argument(
        "--text", "-t",
        help="Text content to scan"
    )
    parser.add_argument(
        "--file", "-f",
        help="File to scan"
    )
    parser.add_argument(
        "--mode", "-m",
        choices=["strict", "balanced", "relaxed"],
        default="strict",
        help="Security policy mode (default: strict)"
    )
    parser.add_argument(
        "--no-auto-mask",
        action="store_true",
        help="Disable automatic masking (P0 still forced)"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Show detailed output"
    )
    parser.add_argument(
        "--output", "-o",
        help="Output directory for reports (default: ./outputs/)"
    )

    args = parser.parse_args()

    # Validate input
    if not args.text and not args.file:
        parser.print_help()
        print("\n❌ Error: Please provide --text or --file")
        return 1

    # Initialize scanner
    scanner = SafeShareScanner(
        mode=args.mode,
        auto_mask=not args.no_auto_mask
    )

    # Run scan
    result = None
    if args.text:
        result = scanner.scan_text(args.text)
    elif args.file:
        result = scanner.scan_file(args.file)

    # Print results
    if result:
        print_summary(result, verbose=args.verbose)

        # Show preview if available
        if args.verbose:
            if result.get("masked_text"):
                print("\n" + "="*50)
                print("MASKED OUTPUT PREVIEW:")
                print("="*50)
                preview = result["masked_text"][:500]
                if len(result["masked_text"]) > 500:
                    preview += "\n... (truncated)"
                print(preview)

            if result.get("redacted_image"):
                print("\n" + "="*50)
                print("IMAGE MASKING INFO:")
                print("="*50)
                masking = result.get("masking_result", {})
                print(f"Style: pixelate (mosaic)")
                print(f"Regions masked: {masking.get('masked', 'N/A')}")
                print(f"Original size: {masking.get('original_size', 'N/A')}")

    return 0 if result and result.get("status") != "error" else 1


if __name__ == "__main__":
    sys.exit(main())
