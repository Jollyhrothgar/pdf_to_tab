"""Web-based annotation tool for tablature symbol labeling."""
import json
import os
from pathlib import Path
from flask import Flask, render_template, jsonify, request, send_from_directory
from flask_cors import CORS
import shutil

app = Flask(__name__)
CORS(app)

# Directories
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / 'data'
IMAGES_DIR = DATA_DIR / 'images'
ANNOTATIONS_DIR = DATA_DIR / 'annotations'

# Ensure directories exist
IMAGES_DIR.mkdir(parents=True, exist_ok=True)
ANNOTATIONS_DIR.mkdir(parents=True, exist_ok=True)

# Label classes for tablature symbols
LABEL_CLASSES = {
    '0': 0, '1': 1, '2': 2, '3': 3, '4': 4,
    '5': 5, '6': 6, '7': 7, '8': 8, '9': 9,
    '10': 10, '11': 11, '12': 12, '13': 13, '14': 14,
    '15': 15, '16': 16, '17': 17, '18': 18, '19': 19,
    '20': 20, '21': 21, '22': 22, '23': 23, '24': 24,
    't': 25,  # Thumb
    'i': 26,  # Index
    'm': 27,  # Middle
    'r': 28,  # Ring
    'H': 29,  # Hammer-on
    'P': 30,  # Pull-off
    'S': 31,  # Slide
}


@app.route('/')
def index():
    """Serve the main annotation interface."""
    return render_template('annotator.html')


@app.route('/api/images')
def list_images():
    """List all available images for annotation."""
    images = []
    for img_file in sorted(IMAGES_DIR.glob('*.png')):
        # Check if annotation exists
        ann_file = ANNOTATIONS_DIR / f"{img_file.stem}.json"
        images.append({
            'filename': img_file.name,
            'annotated': ann_file.exists(),
            'path': f'/images/{img_file.name}'
        })

    return jsonify({'images': images, 'total': len(images)})


@app.route('/images/<path:filename>')
def serve_image(filename):
    """Serve an image file."""
    return send_from_directory(IMAGES_DIR, filename)


@app.route('/api/annotations/<filename>')
def get_annotations(filename):
    """Get existing annotations for an image."""
    ann_file = ANNOTATIONS_DIR / f"{Path(filename).stem}.json"

    if ann_file.exists():
        with open(ann_file, 'r') as f:
            return jsonify(json.load(f))

    return jsonify({'boxes': []})


@app.route('/api/annotations/<filename>', methods=['POST'])
def save_annotations(filename):
    """Save annotations for an image."""
    data = request.json
    ann_file = ANNOTATIONS_DIR / f"{Path(filename).stem}.json"

    # Save as JSON
    with open(ann_file, 'w') as f:
        json.dump(data, f, indent=2)

    return jsonify({'success': True, 'file': str(ann_file)})


@app.route('/api/label_classes')
def get_label_classes():
    """Get available label classes."""
    # Invert the dictionary for easier frontend use
    classes = {v: k for k, v in LABEL_CLASSES.items()}
    return jsonify({'classes': classes, 'count': len(classes)})


@app.route('/api/export/yolo', methods=['POST'])
def export_yolo():
    """Export annotations to YOLO format."""
    export_dir = DATA_DIR / 'yolo_dataset'
    images_out = export_dir / 'images'
    labels_out = export_dir / 'labels'

    # Create directories
    images_out.mkdir(parents=True, exist_ok=True)
    labels_out.mkdir(parents=True, exist_ok=True)

    exported_count = 0

    # Process each annotated image
    for ann_file in ANNOTATIONS_DIR.glob('*.json'):
        img_file = IMAGES_DIR / f"{ann_file.stem}.png"

        if not img_file.exists():
            continue

        # Load annotations
        with open(ann_file, 'r') as f:
            data = json.load(f)

        if not data.get('boxes'):
            continue

        # Copy image
        shutil.copy(img_file, images_out / img_file.name)

        # Convert annotations to YOLO format
        yolo_lines = []
        img_width = data.get('image_width', 1)
        img_height = data.get('image_height', 1)

        for box in data['boxes']:
            label = box['label']
            if label not in LABEL_CLASSES:
                continue

            class_id = LABEL_CLASSES[label]

            # Convert to YOLO format (normalized center x, y, width, height)
            x_center = (box['x'] + box['width'] / 2) / img_width
            y_center = (box['y'] + box['height'] / 2) / img_height
            width = box['width'] / img_width
            height = box['height'] / img_height

            yolo_lines.append(f"{class_id} {x_center} {y_center} {width} {height}")

        # Save YOLO label file
        label_file = labels_out / f"{ann_file.stem}.txt"
        with open(label_file, 'w') as f:
            f.write('\n'.join(yolo_lines))

        exported_count += 1

    # Create data.yaml for YOLO training
    yaml_content = f"""# Banjo Tablature Dataset
path: {export_dir.absolute()}
train: images
val: images  # TODO: split into train/val

# Classes
nc: {len(LABEL_CLASSES)}
names: {list(LABEL_CLASSES.keys())}
"""

    with open(export_dir / 'data.yaml', 'w') as f:
        f.write(yaml_content)

    return jsonify({
        'success': True,
        'exported': exported_count,
        'path': str(export_dir)
    })


@app.route('/api/stats')
def get_stats():
    """Get annotation statistics."""
    total_images = len(list(IMAGES_DIR.glob('*.png')))
    annotated = len(list(ANNOTATIONS_DIR.glob('*.json')))

    # Count total boxes
    total_boxes = 0
    label_counts = {}

    for ann_file in ANNOTATIONS_DIR.glob('*.json'):
        with open(ann_file, 'r') as f:
            data = json.load(f)
            boxes = data.get('boxes', [])
            total_boxes += len(boxes)

            for box in boxes:
                label = box['label']
                label_counts[label] = label_counts.get(label, 0) + 1

    return jsonify({
        'total_images': total_images,
        'annotated_images': annotated,
        'unannotated_images': total_images - annotated,
        'total_boxes': total_boxes,
        'label_distribution': label_counts
    })


if __name__ == '__main__':
    import socket

    # Try to get local IP address
    try:
        # Create a socket to determine the local IP
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
    except Exception:
        local_ip = "YOUR_IP_ADDRESS"

    print("=" * 60)
    print("TABLATURE ANNOTATION TOOL")
    print("=" * 60)
    print(f"Images directory: {IMAGES_DIR}")
    print(f"Annotations directory: {ANNOTATIONS_DIR}")
    port = 5001  # Use 5001 (5000 often used by AirPlay on macOS)
    print(f"\n📱 Access from this computer:")
    print(f"   http://localhost:{port}")
    print(f"\n🌐 Access from other devices on network:")
    print(f"   http://{local_ip}:{port}")
    print("=" * 60)
    app.run(debug=True, host='0.0.0.0', port=port)
