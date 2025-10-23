# Annotation Quick Start Guide

## Goal
Label 100-200 images with bounding boxes around tablature symbols to train YOLOv8 model.

## What to Label

**Fret Numbers**: 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10-24
**Picking**: t (thumb), i (index), m (middle), r (ring)
**Techniques**: H (hammer-on), P (pull-off), S (slide)

**Skip**: Chord names, titles, page numbers, "TAB" labels

## Workflow

### 1. Prepare Images
```bash
# Add your PDF files to examples/ directory
# Then run:
uv run python annotation_tool/prepare_images.py examples/*.pdf

# This creates cropped staff systems in annotation_tool/data/images/
```

### 2. Start Annotation Tool
```bash
uv run python annotation_tool/app.py

# Open browser: http://localhost:5000
```

### 3. Annotate
1. Click an image from left sidebar
2. **Click and drag** to draw bounding box around each symbol
3. Type the label (e.g., "0", "5", "t", "H")
4. Repeat for all symbols on that staff system
5. **Ctrl+S** to save
6. Move to next image with **→** arrow key

### 4. Tips for Good Annotations

✅ **DO:**
- Draw tight boxes (just around the symbol, no extra space)
- Be consistent ("0" not "O", always lowercase "t")
- Label every visible fret number
- Include picking indicators below staff
- Save frequently (Ctrl+S)

❌ **DON'T:**
- Label chord names above staff (we'll handle those separately)
- Label measure numbers or page numbers
- Label "TAB" or "T A B" letters on the left
- Make boxes too big or too small

### 5. Quality Check
After annotating 10-20 images:
```bash
# Check your work
uv run python train_model.py --validate-only
```

This shows:
- Total images annotated
- Total boxes labeled
- Distribution of labels

### 6. Export and Train

After 100+ images:
```bash
# Export to YOLO format (from web UI, click "Export to YOLO")

# Validate dataset
uv run python train_model.py --validate-only

# Install ML dependencies
uv sync --extra ml

# Train model
uv run python train_model.py --epochs 100
```

## Annotation Speed Tips

**Keyboard shortcuts:**
- `→` / `←` : Next/Previous image
- `Ctrl+S` : Save
- `Delete` : Delete selected box

**Strategy:**
1. Do full pages first (get overview)
2. Then do cropped systems (detailed work)
3. Aim for 5-10 images per session
4. Take breaks! Annotation fatigue is real

**Expected time:**
- ~5-10 minutes per staff system
- ~20-30 minutes per full page
- 100 images = 8-15 hours total (spread over days)

## Common Issues

**Box too small to see numbers?**
- Use browser zoom (Ctrl +)
- Original image is high-res, you can draw precise boxes

**Wrong label entered?**
- Click the box in right sidebar
- Edit the text input field
- Changes save on next Ctrl+S

**Accidentally created bad box?**
- Click it, press Delete
- Or click the X in the right sidebar

**Tool feels slow?**
- Close other browser tabs
- If many images, split into batches (move some out of images/ folder temporarily)

## Progress Tracking

The tool shows:
- **Total images**: All PNGs in images/ folder
- **Annotated**: Images with saved JSON files
- **Total boxes**: All labeled symbols across all images

Aim for:
- 100 images minimum (MVP)
- 200 images recommended (good accuracy)
- 500+ images optimal (excellent accuracy)

## Next Steps After Annotation

1. **Export**: Click "Export to YOLO" in web UI
2. **Validate**: `uv run python train_model.py --validate-only`
3. **Train**: `uv run python train_model.py --epochs 100`
4. **Integrate**: Model gets saved to `runs/detect/tablature_detector/weights/best.pt`
5. **Test**: Update pipeline to use trained model instead of Tesseract

## Questions?

Check the annotation_tool/README.md for more details or review the CLAUDE.md file for full project documentation.
