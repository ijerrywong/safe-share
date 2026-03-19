# Test README

This directory contains test files and test cases for Safe Share.

## Test Structure

```
tests/
├── test_images/          # Sample images for testing
├── test_samples/         # Sample text files for testing
├── test_detector.py      # Detection engine tests
├── test_masker.py        # Masking functionality tests
└── test_reporter.py      # Report generation tests
```

## Running Tests

### Install test dependencies:
```bash
pip install pytest pytest-cov
```

### Run all tests:
```bash
cd ..
pytest tests/
```

### Run tests with coverage:
```bash
pytest tests/ --cov=utils --cov-report=html
```

### Run specific test file:
```bash
pytest tests/test_detector.py -v
```

## Test Data

### Test Images
- `test_images/config_screenshot.png` - Code screenshot with credentials
- `test_images/terminal_output.png` - Terminal output with sensitive info
- `test_ids/chat_log.png` - Chat log with personal info

### Test Samples
- `test_samples/api_config.txt` - API configuration with keys
- `test_samples/database_url.txt` - Database connection strings
- `test_samples/user_data.txt` - User personal information

## Expected Test Results

All tests should pass with the following coverage targets:
- Line coverage: > 80%
- Branch coverage: > 70%

## Contributing Tests

When adding new detection patterns, add corresponding test cases:
1. Add test input to appropriate directory
2. Add test case in relevant test file
3. Document expected detection results
4. Ensure all tests pass before submitting PR
