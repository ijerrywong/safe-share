# Changelog

All notable changes to Safe Share will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial release of Safe Share skill
- Core sensitive information detection engine
- Support for image and text scanning
- Smart line-based masking strategy
- Three-tier risk classification (P0/P1/P2)
- Markdown and JSON report generation
- Comprehensive pattern library covering:
  - API keys and tokens
  - Database credentials
  - File paths and configurations
  - Personal information (PII)
  - Infrastructure details
  - Device and user information

### Security
- Zero external network requests
- All processing done locally
- No reading of sensitive system files
- Explainable detection decisions

## [1.0.0] - 2026-03-19

### Features
- 🔍 Multi-format input support (images, text files)
- 🎯 Intelligent detection using regex and keyword matching
- 🎨 Pixelation masking with adjustable block size
- 📊 Detailed security audit reports
- ⚙️ Configurable security modes (strict/balanced/relaxed)
- 📈 Performance: ~1000 lines/second for text scanning

### Detection Coverage
- ✅ API keys (Anthropic, OpenAI, AWS, GitHub, etc.)
- ✅ Database credentials (username, password, connection strings)
- ✅ Personal information (phone, email, SSN, credit cards)
- ✅ File paths (secrets, configs, SSH keys, AI memory files)
- ✅ Infrastructure (IPs, ports, containers, URLs)
- ✅ Device and user information

### Documentation
- Comprehensive README with examples
- API documentation for all modules
- Security audit report format specification
- Contribution guidelines

### Dependencies
- Python 3.8+
- PyYAML 6.0+
- Pillow 10.0+ (for image processing)
- tesseract-ocr (system dependency for OCR)

### Known Limitations
- OCR accuracy depends on image quality
- May have false positives with common technical terms
- Requires tesseract for image scanning
- Best performance on clear, high-resolution screenshots

---

For more details, see [GitHub Releases](https://github.com/your-username/safe-share/releases)
