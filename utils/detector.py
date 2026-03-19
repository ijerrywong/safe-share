#!/usr/bin/env python3
"""
Sensitive Information Detector

Scans text content for patterns matching sensitive data using
regex rules and keyword matching from the rule configuration.
"""

import re
import json
from typing import List, Dict, Any, Tuple, Optional
from dataclasses import dataclass, asdict
from pathlib import Path
import yaml


@dataclass
class Finding:
    """A single detection of sensitive information."""
    type: str
    level: str  # P0, P1, P2
    category: str
    action: str  # masked, warned, ignored
    original: str
    location: Dict[str, Any]  # line, start, end, bbox (for images)
    why: str
    confidence: str = "high"  # high, medium, low


class PatternLoader:
    """Loads and manages detection patterns from YAML config."""

    def __init__(self, rules_path: str):
        self.rules_path = Path(rules_path)
        self.patterns = []
        self.keywords = {"P0": [], "P1": [], "P2": []}
        self._load_rules()

    def _load_rules(self):
        """Load patterns and keywords from YAML file."""
        with open(self.rules_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        # Compile regex patterns
        for pattern_def in config.get('patterns', []):
            compiled = re.compile(pattern_def['pattern'], re.IGNORECASE)
            self.patterns.append({
                'name': pattern_def['name'],
                'regex': compiled,
                'level': pattern_def['level'],
                'category': pattern_def.get('category', 'unknown'),
                'description': pattern_def.get('description', ''),
                'why': pattern_def.get('why', 'Matches sensitive pattern')
            })

            # Check for pattern2 alternative
            if 'pattern2' in pattern_def:
                compiled2 = re.compile(pattern_def['pattern2'], re.IGNORECASE)
                self.patterns.append({
                    'name': pattern_def['name'] + '_alt',
                    'regex': compiled2,
                    'level': pattern_def['level'],
                    'category': pattern_def.get('category', 'unknown'),
                    'description': pattern_def.get('description', ''),
                    'why': pattern_def.get('why', 'Matches sensitive pattern')
                })

        # Load keywords
        keywords_config = config.get('keywords', {})
        for level, words in keywords_config.items():
            self.keywords[level] = words


class SensitiveDetector:
    """Main detector class for finding sensitive information."""

    def __init__(self, rules_path: str = None):
        if rules_path is None:
            rules_path = Path(__file__).parent.parent / "rules" / "sensitive_patterns.yaml"
        self.loader = PatternLoader(rules_path)

    def scan_text(self, text: str, context: str = "text") -> List[Finding]:
        """
        Scan text content for sensitive information.

        Args:
            text: The text content to scan
            context: Either "text" or "image" (affects location tracking)

        Returns:
            List of Finding objects
        """
        findings = []
        lines = text.split('\n')

        for line_num, line in enumerate(lines, 1):
            # Regex pattern matching
            for pattern in self.loader.patterns:
                for match in pattern['regex'].finditer(line):
                    finding = Finding(
                        type=pattern['name'],
                        level=pattern['level'],
                        category=pattern['category'],
                        action="pending",  # Will be determined by policy
                        original=match.group(0),
                        location={
                            "line": line_num,
                            "start": match.start(),
                            "end": match.end(),
                            "context": line.strip()
                        },
                        why=pattern['why'],
                        confidence="high"
                    )
                    findings.append(finding)

            # Keyword matching (case-insensitive)
            line_lower = line.lower()
            for level, keywords in self.loader.keywords.items():
                for keyword in keywords:
                    # Ensure keyword is a string
                    keyword_str = str(keyword)
                    if keyword_str.lower() in line_lower:
                        # Find the actual position in the original line
                        idx = line_lower.find(keyword_str.lower())
                        if idx >= 0:
                            finding = Finding(
                                type=f"keyword_{keyword_str.replace('.', '_').replace(' ', '_')}",
                                level=level,
                                category="keyword",
                                action="pending",
                                original=line[idx:idx+len(keyword_str)],
                                location={
                                    "line": line_num,
                                    "start": idx,
                                    "end": idx + len(keyword),
                                    "context": line.strip()
                                },
                                why=f"Contains sensitive keyword: {keyword_str}",
                                confidence="medium"
                            )
                            findings.append(finding)

        return self._deduplicate_findings(findings)

    def _deduplicate_findings(self, findings: List[Finding]) -> List[Finding]:
        """Remove overlapping detections (keep highest priority)."""
        if not findings:
            return []

        # Sort by level priority and position
        level_order = {"P0": 0, "P1": 1, "P2": 2}
        sorted_findings = sorted(
            findings,
            key=lambda f: (level_order.get(f.level, 3), f.location['line'], f.location['start'])
        )

        unique = []
        for finding in sorted_findings:
            # Check for overlap with existing findings
            is_duplicate = False
            for existing in unique:
                if (existing.location['line'] == finding.location['line'] and
                    existing.location['start'] <= finding.location['start'] <= existing.location['end']):
                    is_duplicate = True
                    break

            if not is_duplicate:
                unique.append(finding)

        return unique

    def classify_risk(self, findings: List[Finding]) -> Dict[str, List[Finding]]:
        """Group findings by risk level."""
        result = {"P0": [], "P1": [], "P2": []}
        for finding in findings:
            if finding.level in result:
                result[finding.level].append(finding)
        return result


def main():
    """Test the detector with sample input."""
    detector = SensitiveDetector()

    # Sample text with various sensitive items
    sample = """
    API Key: sk-ant-api123-456-789-abcdef
    Email: user@example.com
    Phone: 555-123-4567
    Config file at: /root/.openclaw/config.yaml
    Database: postgresql://user:password@localhost:5432/db
    AWS Key: AKIAIOSFODNN7EXAMPLE
    Private key location: ~/.ssh/id_rsa
    """

    findings = detector.scan_text(sample)
    classified = detector.classify_risk(findings)

    print(f"Found {len(findings)} sensitive items:")
    for level, items in classified.items():
        if items:
            print(f"\n{level} ({len(items)} items):")
            for item in items[:3]:  # Show first 3 of each
                print(f"  - [{item.type}] {item.original[:50]}...")


if __name__ == "__main__":
    main()
