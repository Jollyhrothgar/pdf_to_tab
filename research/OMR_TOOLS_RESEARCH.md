# Optical Music Recognition (OMR) Tools Research

## Summary
Research conducted on existing OMR tools and libraries for tablature recognition. **Finding: Very limited existing solutions for banjo/guitar tablature recognition from images.**

---

## Existing OMR Tools

### 1. **oemer** (Python) ⭐
- **Status**: Active, available on PyPI
- **Focus**: Standard music notation (staff notation)
- **Features**: End-to-end OMR, converts images to MusicXML
- **Limitation**: Not designed for tablature
- **Installation**: `pip install oemer`

### 2. **Audiveris** (Java)
- **Status**: Active, open source (GNU AGPLv3)
- **Focus**: Standard music notation
- **Tablature Support**: Limited - can detect 4-line and 6-line tablature but **mostly ignores** rather than transcribes them
- **GitHub Issues**: Multiple users report poor tablature support (issues #742, #634, #754)
- **Limitation**: Not suitable for our use case

### 3. **OCR-tabber** (Python)
- **Status**: Inactive since 2014
- **Focus**: Guitar tablature → ASCII
- **GitHub**: https://github.com/sn0v/OCR-tabber
- **Limitation**: Old, possibly outdated libraries, may not work with modern Python

### 4. **Gamera OTR Toolkit**
- **Status**: Unclear maintenance status
- **Focus**: Historic lute tablature (French, Italian, German) and modern guitar tablature
- **Limitation**: Specialized for specific tablature types, not clear if suitable for banjo

---

## Deep Learning Approaches (2024)

### Recent Research Findings

**YOLO-based OMR**
- YOLOv8 models trained for musical symbol detection (notes, rests, measures)
- Single-pass CNN architecture showing promise for OMR tasks
- No specific implementations found for tablature recognition

**CNN for Tablature**
- Research paper: "Guitar Tablature Estimation with a Convolutional Neural Network" (ISMIR 2019)
- Approaches use spectral CNN kernels and fully convolutional architectures
- Focus on audio-to-tab conversion, not image-to-tab

**Key Takeaway**: Deep learning approaches exist but require:
- Large labeled datasets
- Significant training time and compute resources
- Model development expertise
- Not practical for MVP

---

## Computer Vision Techniques

### Staff Line Detection

**Hough Transform (OpenCV)**
- Standard approach for detecting parallel horizontal lines
- Two implementations:
  - `HoughLines()`: Returns theta and r values
  - `HoughLinesP()`: Probabilistic, returns line endpoints (more efficient)
- Common workflow:
  1. Convert to grayscale
  2. Apply Canny edge detection or thresholding
  3. Run Hough transform to detect lines
  4. Filter for horizontal lines with appropriate length

**Run-Length Encoding (RLE)**
- Alternative approach used in some music recognition systems
- Encodes image column-by-column to find staff line thickness and spacing
- Can be more robust for detecting evenly-spaced parallel lines

### OCR for Numbers and Symbols

**Tesseract OCR**
- Industry-standard open-source OCR engine
- Python interface: `pytesseract`
- Works well for printed numbers
- May require:
  - Preprocessing (threshold, denoise)
  - Bounding box detection to isolate characters
  - Whitelist mode for specific characters (0-9, t, i, m, r, h, p, s)

**Template Matching (OpenCV)**
- Alternative to OCR for recognizing specific symbols
- Match known symbol templates against image
- More reliable for consistent fonts but less flexible

---

## Recommended MVP Approach

### Phase 1: Core Pipeline
1. **PDF → Images**: Use PyMuPDF or pdf2image
2. **Staff Line Detection**: OpenCV Hough Transform
3. **Number/Symbol Detection**: Tesseract OCR with preprocessing
4. **Position Mapping**: Map detected numbers to nearest staff line
5. **Temporal Ordering**: Sort by X-coordinate (left to right)

### Phase 2: Enhanced Recognition
1. **Bar Line Detection**: Vertical line detection for measure boundaries
2. **Chord Symbol Recognition**: OCR in region above staff
3. **Picking Pattern Recognition**: OCR in region below staff
4. **Rhythm Detection**: Analyze beam/bracket graphics

### Phase 3: Advanced Features
1. **Technique Symbols**: H, P, S, bend markers
2. **Repeat Signs**: Detect and interpret
3. **Time Signatures**: Recognition and parsing
4. **Multi-page Support**: Handle complete songs

---

## Technology Stack for MVP

### Required Libraries
```python
opencv-python      # Computer vision, line detection
pytesseract        # OCR for numbers and symbols
pillow             # Image manipulation
pymupdf / pdf2image # PDF to image conversion
numpy              # Numerical operations
```

### Optional Libraries
```python
scikit-image       # Additional image processing
scipy              # Signal processing for line detection
```

---

## Challenges to Expect

1. **Inconsistent PDF Sources**
   - Different fonts, sizes, spacing
   - Varying scan quality
   - Mixed content (metadata, diagrams)

2. **Visual Complexity**
   - Staff lines may interfere with OCR
   - Numbers positioned precisely on lines (not between)
   - Overlapping symbols (picking indicators under staff)

3. **Rhythm Notation**
   - Beams/brackets are graphical elements
   - No standard format for rhythm in tablature
   - May require custom detection algorithms

4. **Technique Symbols**
   - Non-numeric symbols (H, P, S)
   - May be font-dependent
   - Positioning varies between sources

---

## Conclusion

**No turnkey solution exists** for banjo tablature recognition. We must build a custom pipeline using:
- OpenCV for structural detection (lines, measures)
- Tesseract for character recognition
- Custom logic for interpretation and mapping

**Feasibility**: Medium complexity, achievable for MVP with basic features, expandable for advanced recognition.
