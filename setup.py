#!/usr/bin/env python3
"""
Setup script for Safe Share
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read the contents of README file
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text(encoding="utf-8")

setup(
    name="safe-share",
    version="1.0.0",
    author="JerryWong",
    author_email="ijerrywong@gmail.com",
    description="Pre-publish security gate for sensitive information detection and redaction",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/ijerrywong/safe-share",
    project_urls={
        "Bug Tracker": "https://github.com/ijerrywong/safe-share/issues",
        "Documentation": "https://github.com/ijerrywong/safe-share/wiki",
        "Source Code": "https://github.com/ijerrywong/safe-share",
    },
    packages=find_packages(exclude=["tests", "tests.*", "examples", "docs"]),
    python_requires=">=3.8",
    install_requires=[
        "pyyaml>=6.0",
        "pillow>=10.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
            "black>=23.0.0",
            "flake8>=6.0.0",
            "mypy>=1.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "safe-share=main:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Security",
        "Topic :: Software Development :: Quality Assurance",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Operating System :: OS Independent",
    ],
    keywords="security privacy redaction pii sensitive-information ocr masking",
)
