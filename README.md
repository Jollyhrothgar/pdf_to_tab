# PDF to TablEdit Converter

A research project exploring the feasibility of converting PDF files containing 5-string banjo tablature into TablEdit format (.tef/.tg files).

## Project Status

**Proof of Concept / Research Phase**

This project is currently in active development to determine the feasibility of automated conversion from PDF tablature to TablEdit files.

## Overview

This tool aims to:
1. Extract text-based tablature from PDF files
2. Parse banjo tablature notation into structured data
3. Generate TablEdit-compatible files for editing and playback

## Installation

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Project Structure

- `src/` - Source code for the conversion pipeline
  - `pdf_extractor/` - PDF text extraction
  - `tablature_parser/` - Tablature parsing logic
  - `tabledit_generator/` - TablEdit file generation
- `tests/` - Unit and integration tests
- `examples/` - Example PDF files for testing
- `research/` - Research notes and documentation

## Usage

*Coming soon - project is in development*

## Development

See [CLAUDE.md](CLAUDE.md) for detailed development guidance.
