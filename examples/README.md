# Safe Share Examples

This directory contains example files to demonstrate Safe Share's capabilities.

## Example Files

### example_config.txt
A sample configuration file containing various types of sensitive information:
- Database credentials
- API keys
- AWS credentials
- Local service URLs
- File paths
- Personal information

## Running Examples

### Scan a text file:
```bash
cd ..
python3 main.py --file examples/example_config.txt
```

### Scan an image:
```bash
python3 main.py --file examples/sample_screenshot.png
```

### View the results:
```bash
# View the redacted output
cat outputs/redacted_example_config.txt

# View the detailed report
cat outputs/risk_report.md

# View the JSON findings
cat outputs/findings.json | python3 -m json.tool
```

## Expected Output

When scanning `example_config.txt`, Safe Share should detect:
- 3 P0 items (API keys, credentials, PII)
- 5 P1 items (file paths, infrastructure)
- 2 P2 items (business context)

Total: 10 sensitive items detected and masked.
