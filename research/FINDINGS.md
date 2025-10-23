# Research Findings

## TablEdit File Format (.tef)

### Key Findings
- **Proprietary Format**: The .tef format is closed-source and has no public specification
- **No Direct Libraries**: No Python libraries exist for directly generating .tef files
- **Import Capabilities**: TablEdit can import: ASCII tablature, MIDI, ABC, GuitarPro, PowerTab, MusicXML
- **Export Capabilities**: TablEdit can export to: ASCII, HTML, ABC, RTF, MIDI, NIFF, Lilypond, WAV

### Recommended Approach
Instead of generating .tef files directly, we should:
1. **Create an intermediate JSON representation** of banjo tablature
2. **Build a browser-based player/viewer** for playback and visualization
3. **Optionally export to ASCII tablature** for TablEdit import (secondary goal)

This approach is more sustainable and allows us to build banjo-specific features without reverse engineering proprietary formats.

---

## 5-String Banjo Tablature Notation

### Tuning
- **Open G (gDGBD)**: Most common tuning, considered "standard"
- String representation (top to bottom in tab):
  - 1st string: D (highest pitch)
  - 2nd string: B
  - 3rd string: G
  - 4th string: D
  - 5th string: g (short thumb string, higher pitch than 4th)

### Basic Notation
- **Numbers**: Indicate which fret to press (0 = open string)
- **Timing**: Represented by spacing and note values
- **Right-hand fingers**:
  - T = Thumb
  - I = Index
  - M = Middle
  - R = Ring

### Technique Symbols
- **H**: Hammer-on
- **P**: Pull-off
- **S**: Slide
- **^**: Bend
- **~**: Vibrato
- **T under number**: Thumb strike on strings other than 5th

### Example Tablature Structure
```
D |--0----2----0----|
B |----1----1----1--|
G |0---------0------|
D |-----------------|
g |5----5----5------|
   T  I M  T  I M T
```

---

## ASCII Tablature Format

### TablEdit ASCII Import
- TablEdit can import plain ASCII tablature files
- Requires setup parameters: time signature, character spacing
- Automatically recognizes tablature lines based on number of lines:
  - 5 lines = banjo
  - 4 lines = dulcimer/mandolin/bass
  - 6 lines = guitar

### Format Requirements
- String lines with numbers representing frets
- Character spacing must be consistent
- Measures can span multiple lines
- Minimal preparation needed

---

## Proposed Data Structure

### JSON Representation
```json
{
  "metadata": {
    "title": "Song Name",
    "artist": "Artist Name",
    "tuning": "gDGBD",
    "tempo": 120,
    "timeSignature": "4/4"
  },
  "measures": [
    {
      "number": 1,
      "notes": [
        {
          "string": 5,
          "fret": 0,
          "duration": "quarter",
          "technique": null,
          "rightHand": "T"
        }
      ]
    }
  ]
}
```

---

## Technology Recommendations

### Phase 1: PDF → Structured Data
- **pdfplumber**: Extract text from PDFs
- **Regex patterns**: Parse tablature notation
- **JSON**: Intermediate representation

### Phase 2: Browser Player
- **HTML5 Audio API**: Generate tones for playback
- **Canvas or SVG**: Render tablature visually
- **JavaScript**: Interactive controls

### Phase 3: Optional Exports
- **ASCII tablature**: Plain text for TablEdit import
- **MIDI**: For other software compatibility
- **MusicXML**: Standard music notation format
