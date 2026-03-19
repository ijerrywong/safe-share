---
name: safe-share
description: Pre-publish security gate that scans images and text for sensitive information, applies risk-based redaction (P0/P1/P2), and generates audit reports. Use this skill whenever the user is about to share content publicly - posting screenshots, sharing logs, publishing code snippets, sending messages, or uploading files to chat/docs/social media. This skill prevents data leaks by detecting and masking API keys, credentials, personal data, internal paths, and other sensitive information before distribution.
---

# Safe Share - Pre-Publish Security Gate

A security-first content sanitization system that scans, classifies, and redacts sensitive information before public sharing.

## Core Philosophy

**"Better to over-redact than to leak"** - This skill prioritizes security over convenience. When in doubt, it flags and masks content.

## What This Skill Does

1. **Parse** content (images via OCR, text directly)
2. **Detect** sensitive patterns using regex + keyword rules
3. **Classify** findings by risk level (P0/P1/P2)
4. **Redact** based on security policy mode
5. **Report** findings with explanations

## Risk Classification

### P0 - Critical (Always Masked)
- **Credentials**: API keys, tokens, passwords, private keys
- **Personal Data**: ID numbers, phone numbers, email addresses
- **Secrets**: Cookies, webhooks, session tokens

### P1 - High (Masked by Default)
- **Paths**: File paths (/root/.openclaw, ~/.aws, .env)
- **Internal IPs**: 10.x.x.x, 192.168.x.x, localhost
- **Internal URLs**: Internal domains, endpoints
- **Config Files**: USER.md, MEMORY.md, identity files

### P2 - Medium (Warning Only)
- **Project names**: Bot names, internal project names
- **Infrastructure**: Container names, hostnames
- **Business logic**: Workflow descriptions, system architecture

## Security Modes

### strict (Default)
- P0: **Force mask**
- P1: **Auto mask**
- P2: **Warn only**

### balanced
- P0: **Force mask**
- P1: **Warn + optional mask**
- P2: **Warn only**

### relaxed
- P0: **Force mask**
- P1: **Warn only (no mask)**
- P2: **Ignore**

## Usage

### Basic Usage

```
Scan this screenshot before I post it
```

```
Check these logs for sensitive info
```

```
Safe-share this text: [paste content]
```

### With Options

```
Scan in strict mode with auto-masking enabled
```

```
Check this in balanced mode, don't auto-mask P1 items
```

## Output Structure

After scanning, this skill generates:

### 1. Redacted Output
- **Images**: Path to masked image (black/red bars over sensitive areas)
- **Text**: Sanitized text with `[REDACTED]` placeholders

### 2. risk_report.md
Human-readable report with:
- List of all detected sensitive items
- Risk level for each item
- Location/context
- Explanation of why it was flagged

### 3. findings.json
Machine-readable structured output:
```json
[
  {
    "type": "api_key",
    "level": "P0",
    "action": "masked",
    "original": "sk-ant-...",
    "location": {"line": 42, "bbox": [100, 200, 300, 220]},
    "why": "Matches Anthropic API key pattern"
  }
]
```

## Input Formats

### Images
- Screenshots (PNG, JPG)
- Code screenshots
- Terminal screenshots
- Chat/Discord/Slack screenshots

### Text
- Log files
- Markdown documents
- Code snippets
- Chat transcripts
- Config files

## How It Works

### Step 1: Parse Content
- **Images**: Extract text via OCR + bounding box coordinates
- **Text**: Direct parsing with line tracking

### Step 2: Pattern Detection
Uses rule-based engine (`rules/sensitive_patterns.yaml`):
- **Regex patterns**: API keys, IPs, emails, etc.
- **Keyword matching**: .env, USER.md, secret, password
- **Path recognition**: Unix/Windows file paths

### Step 3: Risk Classification
Map detected patterns to P0/P1/P2 based on:
- Information sensitivity
- Potential impact if leaked
- Regulatory requirements

### Step 4: Apply Policy
Execute redaction based on selected mode:
- **Force mask**: Cannot be disabled
- **Auto mask**: Applied by default, reversible
- **Warn**: Notification only, no changes

### Step 5: Generate Reports
Create both human (Markdown) and machine (JSON) outputs

## Extension Rules

The rule engine is extensible. Add new patterns to `rules/sensitive_patterns.yaml`:

```yaml
custom_patterns:
  - name: "internal_tool_token"
    pattern: 'tok-[a-f0-9]{32}'
    level: "P0"
    description: "Internal tool authentication token"
```

## Safety Guarantees

1. **No external network access** - All processing is local
2. **No reading sensitive files** - Only processes provided input
3. **Explainable decisions** - Every detection includes reasoning
4. **Human-in-the-loop** - User reviews all findings before use

## When to Use This Skill

Use this skill **before**:
- Posting screenshots on social media
- Sharing logs in chat/forums
- Publishing code with config
- Sending screenshots in emails
- Uploading to documentation
- Sharing debug output

## Integration Example

This skill can be used as a pre-hook in other workflows:

```python
# In another skill or script
result = subprocess.run([
    "python", "main.py",
    "--input", screenshot_path,
    "--mode", "strict",
    "--auto-mask", "true"
])
# Use redacted output for publishing
```

## Limitations

- **Not 100% accurate** - Pattern matching has false positives/negatives
- **Requires human review** - Always check the report before trusting
- **OCR errors** - Image quality affects detection accuracy
- **Context dependent** - Some strings may be safe in certain contexts

## Best Practices

1. **Always review the report** - Don't blindly trust auto-redaction
2. **Choose appropriate mode** - strict for public, relaxed for internal
3. **Keep rules updated** - Add new patterns as you discover them
4. **Test with samples** - Verify behavior before production use

## Troubleshooting

### Too many false positives?
- Switch to `balanced` or `relaxed` mode
- Review and adjust regex patterns in rules
- Add exceptions for known-safe strings

### Missing detections?
- Check OCR quality for images
- Add new patterns to rule file
- Report the pattern for future improvement

### OCR failing?
- Ensure image is clear and high-resolution
- Try cropping to relevant area
- For code, prefer text input over screenshots

## Version

1.0.0 - Initial release with core detection and redaction capabilities
