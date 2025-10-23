# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This project converts PDF files containing 5-string banjo tablature into structured JSON format using computer vision and OCR. The goal is to create a machine-readable representation that can be used for playback, visualization, and potentially export to other formats (TablEdit, ASCII tab, etc.).

**Current Status**: MVP - Basic recognition working, accuracy needs improvement

## Architecture

### Image-Based Recognition Pipeline

The project uses an image processing approach (not text extraction) because:
1. PDFs vary widely in how they're generated (scanned, programmatically created, etc.)
2. Tablature staff lines are graphical elements, not text
3. Image processing provides universal compatibility across different PDF sources

### Core Modules

```
src/
├── image_processor/          # Computer vision modules
│   ├── pdf_to_image.py      # PDF → image conversion (PyMuPDF)
│   ├── staff_detector.py    # Staff line detection (OpenCV Hough Transform)
│   └── symbol_recognizer.py # OCR for numbers/symbols (Tesseract)
├── tablature_parser/         # Data structures
│   └── data_structures.py   # JSON-serializable tablature representation
└── pipeline.py              # Complete end-to-end pipeline
```

### Processing Flow

1. **PDF → Images** (300 DPI)
   - Uses PyMuPDF (fitz) for high-quality rasterization
   - Output: NumPy arrays (BGR format)

2. **Staff Line Detection**
   - Converts to grayscale
   - Applies binary threshold and morphological operations
   - Uses Hough Transform to detect horizontal lines
   - Clusters lines by Y-coordinate
   - Groups into 5-line staff systems

3. **Symbol Recognition**
   - Extracts ROI for each staff system
   - Preprocesses with threshold and denoising
   - Runs Tesseract OCR with character whitelist: `0123456789tihmprHPSs`
   - Returns symbols with position and confidence

4. **Position Mapping**
   - Assigns each symbol to nearest staff line (string)
   - Sorts by X-coordinate for temporal ordering
   - Filters by distance threshold (half line spacing)

5. **JSON Output**
   - Structured format: metadata → systems → measures → notes
   - Each note includes: string, fret, x_position
   - Serializable to/from JSON

## Key Technical Details

### 5-String Banjo Tablature Format

- **5 horizontal staff lines** representing strings (top to bottom):
  - String 0 (Line 1): D - 1st string (highest pitch)
  - String 1 (Line 2): B - 2nd string
  - String 2 (Line 3): G - 3rd string
  - String 3 (Line 4): D - 4th string
  - String 4 (Line 5): g - 5th string (thumb, higher than 4th)

- **Default tuning**: gDGBD (Open G)

- **Numbers on lines**: Fret positions (0 = open string)

- **Additional notation** (future enhancement):
  - Chord symbols above staff
  - Picking patterns below (t=thumb, i=index, m=middle, r=ring)
  - Technique symbols: H (hammer-on), P (pull-off), S (slide)
  - Bar lines for measure boundaries
  - Rhythm beams/brackets

### Staff Detection Parameters

- **Hough Transform settings**:
  - `minLineLength=200`: Minimum pixels for valid line
  - `maxLineGap=20`: Maximum gap in discontinuous line
  - Angle threshold: ±5° from horizontal

- **Line clustering**:
  - Y-tolerance: 10 pixels (merge similar Y-positions)
  - Expected lines per staff: 5
  - Gap detection: 2x median spacing indicates system boundary

### OCR Configuration

- **Tesseract PSM**: 11 (sparse text, no particular order)
- **Character whitelist**: Numbers and common tab symbols
- **Confidence threshold**: 30% minimum
- **Preprocessing**: Binary threshold + denoising + histogram equalization

## Development Commands

### Environment Setup

```bash
# Install dependencies
uv sync

# Install dev dependencies
uv sync --extra dev
```

### Running the Pipeline

```bash
# Process a single PDF
uv run python src/pipeline.py

# Run individual modules for testing
uv run python src/image_processor/pdf_to_image.py
uv run python src/image_processor/staff_detector.py
cd src/image_processor && uv run python symbol_recognizer.py

# Test data structures
uv run python src/tablature_parser/data_structures.py
```

### Testing

```bash
# Run tests (when implemented)
uv run pytest

# Run with coverage
uv run pytest --cov=src --cov-report=html
```

## Output Files

```
output/
├── images/                    # Converted PDF pages
│   └── page_1.png
├── page_1_staffs.png         # Staff detection visualization
├── page_1_symbols.png        # Symbol recognition visualization
├── red_haird_boy.json        # Structured tablature data
└── example_tablature.json    # Test/example data
```

## Known Limitations (MVP)

1. **OCR Accuracy**: Current recognition is ~30-40% accurate
   - Numbers directly on staff lines have low contrast
   - Font size/style affects recognition
   - Adjacent numbers sometimes merge ("2" + "6" → "26")

2. **Missing Features**:
   - No measure boundary detection (bar lines)
   - No chord symbol extraction
   - No picking pattern recognition
   - No technique symbol detection (H, P, S)
   - No rhythm/timing information

3. **Single Page**: Currently processes one page at a time

4. **No TablEdit Export**: JSON output only (ASCII export planned)

## Improvement Priorities

### Phase 1: Better OCR
- [ ] Improve preprocessing (adaptive threshold, better denoising)
- [ ] Remove staff lines before OCR (reduce interference)
- [ ] Template matching for numbers (alternative to OCR)
- [ ] Post-processing filters (reject invalid fret numbers >24)

### Phase 2: Additional Recognition
- [ ] Detect vertical bar lines for measure boundaries
- [ ] Extract chord symbols (region above staff)
- [ ] Recognize picking indicators (region below staff)
- [ ] Detect technique symbols (H, P, S, etc.)

### Phase 3: Export Formats
- [ ] ASCII tablature export (for TablEdit import)
- [ ] MIDI generation for playback
- [ ] Browser-based visualization/player

### Phase 4: Robustness
- [ ] Handle multi-page documents
- [ ] Support varying DPI and scan quality
- [ ] Handle non-standard layouts
- [ ] Add error recovery and validation

## Troubleshooting

### Tesseract Not Found
If you get "TesseractNotFoundError":
```bash
# macOS
brew install tesseract

# Linux
sudo apt-get install tesseract-ocr

# Windows
# Download installer from: https://github.com/UB-Mannheim/tesseract/wiki
```

### Poor OCR Results
- Increase PDF DPI (default: 300, try 400 or 600)
- Check `output/page_1_symbols.png` to see what was recognized
- Adjust `confidence` threshold in `symbol_recognizer.py`
- Try different preprocessing in `preprocess_for_ocr()`

### Staff Lines Not Detected
- Check `output/page_1_staffs.png` visualization
- Adjust `min_line_length` parameter (default: 200)
- May need to tune Hough Transform thresholds for different PDF styles

## Data Structure Reference

### JSON Output Format

```json
{
  "metadata": {
    "title": "Song Name",
    "arranger": "Arranger Name",
    "key": "Key of G",
    "capo": "capo 2",
    "tuning": "gDGBD",
    "tempo": 120,
    "time_signature": "4/4"
  },
  "systems": [
    {
      "system_number": 1,
      "measures": [
        {
          "number": 1,
          "notes": [
            {
              "string": 0,
              "fret": 0,
              "x_position": 450.5,
              "technique": null,
              "right_hand": "t",
              "duration": null
            }
          ],
          "chord": "G",
          "time_signature": "4/4"
        }
      ],
      "y_position": 444.0
    }
  ],
  "page_count": 1
}
```

## Research Documentation

See `research/` directory for:
- `FINDINGS.md`: Initial research on banjo tablature notation
- `OMR_TOOLS_RESEARCH.md`: Survey of existing OMR tools and techniques

## Future Vision

The long-term goal is to create a banjo-specific tablature tool that:
1. Accurately converts existing PDF tabs to structured format
2. Provides browser-based playback and visualization
3. Supports editing and annotation
4. Exports to multiple formats (including TablEdit for compatibility)
5. Potentially replaces TablEdit as the community standard tool
