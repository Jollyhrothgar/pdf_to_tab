"""Prepare images from PDFs for annotation."""
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from src.image_processor.pdf_to_image import PDFConverter
from src.image_processor.staff_detector import StaffDetector
import cv2


def prepare_pdf_for_annotation(pdf_path: str, output_dir: str = None, dpi: int = 300):
    """
    Convert PDF to images and optionally crop to individual staff systems.

    Args:
        pdf_path: Path to PDF file
        output_dir: Output directory (default: annotation_tool/data/images)
        dpi: Resolution for conversion
    """
    if output_dir is None:
        output_dir = Path(__file__).parent / 'data' / 'images'
    else:
        output_dir = Path(output_dir)

    output_dir.mkdir(parents=True, exist_ok=True)

    pdf_path = Path(pdf_path)
    print(f"Processing: {pdf_path.name}")

    # Convert PDF to images
    converter = PDFConverter(pdf_path, dpi=dpi)
    images = converter.convert_to_images()

    print(f"  Converted {len(images)} page(s)")

    # Process each page
    for page_num, img in enumerate(images, 1):
        # Save full page
        page_filename = f"{pdf_path.stem}_page_{page_num}.png"
        page_path = output_dir / page_filename
        cv2.imwrite(str(page_path), img)
        print(f"  ✓ Saved: {page_filename}")

        # Optionally crop to individual staff systems for easier annotation
        detector = StaffDetector(img)
        systems = detector.detect_staff_systems(min_line_length=200)

        if systems:
            print(f"  Found {len(systems)} staff systems")

            for sys_num, system in enumerate(systems, 1):
                # Crop to system with padding
                padding = 50
                y_start = max(0, int(system.top - padding))
                y_end = min(img.shape[0], int(system.bottom + padding))
                x_start = int(min(line.x_start for line in system.lines))
                x_end = int(max(line.x_end for line in system.lines))

                system_img = img[y_start:y_end, x_start:x_end]

                system_filename = f"{pdf_path.stem}_p{page_num}_sys{sys_num}.png"
                system_path = output_dir / system_filename
                cv2.imwrite(str(system_path), system_img)

            print(f"  ✓ Saved {len(systems)} cropped staff systems")


def main():
    """Process PDFs from examples directory."""
    import argparse

    parser = argparse.ArgumentParser(description='Prepare PDF images for annotation')
    parser.add_argument('pdf_files', nargs='+', help='PDF files to process')
    parser.add_argument('--dpi', type=int, default=300, help='DPI for conversion (default: 300)')
    parser.add_argument('--output', type=str, help='Output directory')
    parser.add_argument('--full-page-only', action='store_true',
                       help='Only save full pages, not individual systems')

    args = parser.parse_args()

    for pdf_file in args.pdf_files:
        if not Path(pdf_file).exists():
            print(f"Error: File not found: {pdf_file}")
            continue

        prepare_pdf_for_annotation(pdf_file, args.output, args.dpi)

    print(f"\nDone! Images saved to: {args.output or 'annotation_tool/data/images'}")
    print("Start the annotation tool with: uv run python annotation_tool/app.py")


if __name__ == '__main__':
    main()
