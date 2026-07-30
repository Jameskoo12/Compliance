[build-system]
requires = ["setuptools>=61.0"]
build-backend = "setuptools.build_meta"

[project]
name = "weekly-compliance-tracker"
version = "1.0.0"
description = "Turn a compliance grid export into a Compliance Brief, Overdue Report, and Team Newsletter (Word docs)."
readme = "README.md"
requires-python = ">=3.9"
license = { text = "MIT" }
authors = [{ name = "Long Road Energy" }]
keywords = ["compliance", "reporting", "docx", "energy", "operations"]
dependencies = [
    "openpyxl>=3.1",
    "python-docx>=1.1",
]

[project.scripts]
compliance-tracker = "compliance_tracker.cli:main"

[project.urls]
Homepage = "https://github.com/your-org/weekly-compliance-tracker"

[tool.setuptools]
packages = ["compliance_tracker"]
