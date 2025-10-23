# Tablature Annotation Tool

Web-based tool for creating labeled training data for YOLO-based tablature symbol recognition.

## Quick Start

```bash
# Run the annotation server
uv run python annotation_tool/app.py

# Open browser to http://localhost:5000
```

## How to Use

### 1. Prepare Images
Place tablature images (PNG format) in `annotation_tool/data/images/`

### 2. Annotate
1. Click an image from the list on the left
2. Draw bounding boxes by click-and-drag on the canvas
3. Enter the label for each box:
   - Numbers: 0-9 (fret positions)
   - 10-24 (higher frets)
   - `t` = thumb, `i` = index, `m` = middle, `r` = ring
   - `H` = hammer-on, `P` = pull-off, `S` = slide
4. Save with **Ctrl+S** or the Save button

### 3. Keyboard Shortcuts
- **Click + Drag**: Draw bounding box
- **0-9**: Quick label (numbers)
- **Del**: Delete selected box
- **Ctrl+S**: Save annotations
- **→**: Next image
- **←**: Previous image

### 4. Export for Training
Click "Export to YOLO" button to convert annotations to YOLO format.

Output location: `annotation_tool/data/yolo_dataset/`
- `images/` - Training images
- `labels/` - YOLO format labels (.txt files)
- `data.yaml` - Dataset configuration

## Label Classes

**Fret Numbers** (0-24): Numbers indicating fret positions

**Picking Indicators**:
- `t` - Thumb
- `i` - Index finger
- `m` - Middle finger
- `r` - Ring finger

**Techniques**:
- `H` - Hammer-on
- `P` - Pull-off
- `S` - Slide

## Annotation Tips

1. **Be Precise**: Draw tight boxes around each symbol
2. **Consistency**: Use consistent labeling (always use '0' not 'O')
3. **Context**: Label symbols that appear on or near staff lines
4. **Skip**: Don't label chord names, titles, or other metadata
5. **Quality > Quantity**: 100 well-labeled images > 500 poorly labeled ones

## Training Data Goals

**Minimum for MVP**: 100-150 annotated images
**Recommended**: 200-300 images
**Optimal**: 500+ images with variety:
- Different fonts/styles
- Various scan qualities
- Multiple arrangers
- Different instruments (guitar tabs can help too)

## Next Steps

After collecting ~100-200 labeled images:

```bash
# Install ML dependencies
uv sync --extra ml

# Train YOLO model (see training documentation)
python train_model.py
```

## File Structure

```
annotation_tool/
├── app.py                    # Flask backend
├── templates/
│   └── annotator.html        # Web interface
├── data/
│   ├── images/              # Source images
│   ├── annotations/         # JSON annotations
│   └── yolo_dataset/        # Exported YOLO format
│       ├── images/
│       ├── labels/
│       └── data.yaml
```

## Troubleshooting

**No images appear**: Make sure PNG files are in `data/images/`
**Can't save**: Check file permissions on `data/annotations/`
**Port 5000 busy**: Change port in `app.py` line: `app.run(debug=True, port=5000)`
