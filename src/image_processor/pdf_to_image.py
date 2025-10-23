"""Convert PDF pages to images for processing."""
import fitz  # PyMuPDF
from pathlib import Path
from typing import List
import numpy as np
from PIL import Image


class PDFConverter:
    """Convert PDF files to images."""

    def __init__(self, pdf_path: str, dpi: int = 300):
        """
        Initialize PDF converter.

        Args:
            pdf_path: Path to PDF file
            dpi: Resolution for image conversion (higher = better quality but larger files)
        """
        self.pdf_path = Path(pdf_path)
        self.dpi = dpi
        self.zoom = dpi / 72  # PDF default is 72 DPI

    def convert_to_images(self, output_dir: str = None) -> List[np.ndarray]:
        """
        Convert all PDF pages to images.

        Args:
            output_dir: Optional directory to save images (if None, returns in memory)

        Returns:
            List of numpy arrays representing images (one per page)
        """
        images = []
        doc = fitz.open(self.pdf_path)

        try:
            for page_num in range(len(doc)):
                page = doc[page_num]

                # Create transformation matrix for scaling
                mat = fitz.Matrix(self.zoom, self.zoom)

                # Render page to pixmap
                pix = page.get_pixmap(matrix=mat)

                # Convert to numpy array
                img_array = np.frombuffer(pix.samples, dtype=np.uint8)
                img_array = img_array.reshape(pix.height, pix.width, pix.n)

                # Convert RGBA to RGB if necessary
                if pix.n == 4:
                    img_array = img_array[:, :, :3]

                images.append(img_array)

                # Optionally save to disk
                if output_dir:
                    output_path = Path(output_dir)
                    output_path.mkdir(parents=True, exist_ok=True)
                    img_file = output_path / f"page_{page_num + 1}.png"
                    Image.fromarray(img_array).save(img_file)
                    print(f"Saved: {img_file}")

        finally:
            doc.close()

        return images

    def get_page_count(self) -> int:
        """Get the number of pages in the PDF."""
        doc = fitz.open(self.pdf_path)
        count = len(doc)
        doc.close()
        return count


def main():
    """Test PDF to image conversion."""
    pdf_path = '/Users/mike/workspace/pdf_to_tabledit/examples/red_haird_boy.pdf'
    output_dir = '/Users/mike/workspace/pdf_to_tabledit/output/images'

    converter = PDFConverter(pdf_path, dpi=300)
    print(f"PDF has {converter.get_page_count()} page(s)")

    print(f"\nConverting PDF to images at {converter.dpi} DPI...")
    images = converter.convert_to_images(output_dir=output_dir)

    print(f"\nConverted {len(images)} page(s)")
    for i, img in enumerate(images):
        print(f"  Page {i + 1}: {img.shape[1]}x{img.shape[0]} pixels")


if __name__ == '__main__':
    main()
