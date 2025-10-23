"""Train YOLO model on annotated tablature data."""
from pathlib import Path
import sys


def train_yolo_model(data_yaml: str, epochs: int = 100, imgsz: int = 640, batch: int = 16):
    """
    Train YOLOv8 model on tablature dataset.

    Args:
        data_yaml: Path to data.yaml configuration file
        epochs: Number of training epochs
        imgsz: Image size for training
        batch: Batch size
    """
    try:
        from ultralytics import YOLO
    except ImportError:
        print("Error: ultralytics not installed. Install with:")
        print("  uv sync --extra ml")
        sys.exit(1)

    data_path = Path(data_yaml)
    if not data_path.exists():
        print(f"Error: data.yaml not found at {data_path}")
        print("Have you exported annotations from the annotation tool?")
        sys.exit(1)

    print("=" * 60)
    print("TRAINING TABLATURE SYMBOL DETECTION MODEL")
    print("=" * 60)
    print(f"Dataset: {data_path}")
    print(f"Epochs: {epochs}")
    print(f"Image size: {imgsz}")
    print(f"Batch size: {batch}")
    print("=" * 60)

    # Load a pretrained YOLOv8 model (nano model for speed)
    model = YOLO('yolov8n.pt')

    # Train the model
    results = model.train(
        data=str(data_path),
        epochs=epochs,
        imgsz=imgsz,
        batch=batch,
        name='tablature_detector',
        patience=20,  # Early stopping patience
        save=True,
        plots=True,
        device='mps' if sys.platform == 'darwin' else 'cuda'  # Use MPS on Mac, CUDA on Linux/Windows
    )

    print("\n" + "=" * 60)
    print("TRAINING COMPLETE!")
    print("=" * 60)
    print(f"Model saved to: runs/detect/tablature_detector/weights/best.pt")
    print("\nTo use this model in the pipeline:")
    print("  1. Copy the .pt file to models/tablature_detector.pt")
    print("  2. Update the pipeline to use YOLO instead of Tesseract")
    print("=" * 60)

    return results


def validate_dataset(data_yaml: str):
    """Validate dataset before training."""
    import yaml

    with open(data_yaml, 'r') as f:
        config = yaml.safe_load(f)

    dataset_path = Path(config['path'])
    images_path = dataset_path / config['train']
    labels_path = dataset_path / 'labels'

    image_count = len(list(images_path.glob('*.png')))
    label_count = len(list(labels_path.glob('*.txt')))

    print("\nDataset Validation:")
    print(f"  Images: {image_count}")
    print(f"  Labels: {label_count}")
    print(f"  Classes: {config['nc']}")
    print(f"  Class names: {config['names'][:10]}..." if len(config['names']) > 10 else f"  Class names: {config['names']}")

    if image_count == 0:
        print("\n⚠️  Warning: No images found!")
        return False

    if label_count == 0:
        print("\n⚠️  Warning: No labels found!")
        return False

    if image_count != label_count:
        print(f"\n⚠️  Warning: Mismatch between images ({image_count}) and labels ({label_count})")

    if image_count < 50:
        print(f"\n⚠️  Warning: Only {image_count} images. Recommended minimum: 100")

    return True


def main():
    """Train model from command line."""
    import argparse

    parser = argparse.ArgumentParser(description='Train YOLO model for tablature recognition')
    parser.add_argument('--data', type=str,
                       default='annotation_tool/data/yolo_dataset/data.yaml',
                       help='Path to data.yaml')
    parser.add_argument('--epochs', type=int, default=100,
                       help='Number of training epochs')
    parser.add_argument('--imgsz', type=int, default=640,
                       help='Image size for training')
    parser.add_argument('--batch', type=int, default=16,
                       help='Batch size')
    parser.add_argument('--validate-only', action='store_true',
                       help='Only validate dataset, don\'t train')

    args = parser.parse_args()

    # Validate dataset
    if not validate_dataset(args.data):
        print("\n❌ Dataset validation failed. Please fix issues before training.")
        sys.exit(1)

    if args.validate_only:
        print("\n✅ Dataset validation passed!")
        sys.exit(0)

    # Check for sufficient data
    import yaml
    with open(args.data, 'r') as f:
        config = yaml.safe_load(f)

    dataset_path = Path(config['path'])
    images_path = dataset_path / config['train']
    image_count = len(list(images_path.glob('*.png')))

    if image_count < 50:
        response = input(f"\nOnly {image_count} images. Training may not be effective. Continue? (y/n): ")
        if response.lower() != 'y':
            print("Training cancelled.")
            sys.exit(0)

    # Train
    train_yolo_model(args.data, args.epochs, args.imgsz, args.batch)


if __name__ == '__main__':
    main()
