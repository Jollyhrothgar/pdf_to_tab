"""Complete pipeline for converting PDF tablature to structured JSON."""
import cv2
import numpy as np
from pathlib import Path
from typing import List, Dict, Any

from image_processor.pdf_to_image import PDFConverter
from image_processor.staff_detector import StaffDetector, StaffSystem
from image_processor.symbol_recognizer import SymbolRecognizer, Symbol
from tablature_parser.data_structures import (
    BanjoTablature, TablatureMetadata, StaffSystemData,
    Measure, Note
)


class TablaturePipeline:
    """Complete pipeline for processing PDF tablature."""

    def __init__(self, pdf_path: str, dpi: int = 300):
        """
        Initialize pipeline.

        Args:
            pdf_path: Path to PDF file
            dpi: Resolution for image conversion
        """
        self.pdf_path = Path(pdf_path)
        self.dpi = dpi
        self.images = []
        self.staff_systems = []
        self.symbols = []

    def run(self, output_json: str = None, save_visualizations: bool = True) -> BanjoTablature:
        """
        Run the complete pipeline.

        Args:
            output_json: Optional path to save JSON output
            save_visualizations: Whether to save visualization images

        Returns:
            BanjoTablature object with extracted data
        """
        print("=" * 60)
        print("BANJO TABLATURE RECOGNITION PIPELINE")
        print("=" * 60)

        # Step 1: Convert PDF to images
        print("\n[1/5] Converting PDF to images...")
        self.images = self._convert_pdf()
        print(f"  ✓ Converted {len(self.images)} page(s)")

        # Step 2: Detect staff systems
        print("\n[2/5] Detecting staff lines...")
        self.staff_systems = self._detect_staff_systems()
        total_systems = sum(len(systems) for systems in self.staff_systems)
        print(f"  ✓ Found {total_systems} staff systems")

        # Step 3: Recognize symbols
        print("\n[3/5] Recognizing symbols with OCR...")
        self.symbols = self._recognize_symbols()
        total_symbols = sum(sum(len(s) for s in page_symbols) for page_symbols in self.symbols)
        print(f"  ✓ Recognized {total_symbols} symbols")

        # Step 4: Convert to structured data
        print("\n[4/5] Converting to structured format...")
        tablature = self._convert_to_tablature()
        print(f"  ✓ Created tablature with {len(tablature.systems)} systems")

        # Step 5: Save outputs
        print("\n[5/5] Saving outputs...")
        if output_json:
            tablature.save_json(output_json)
            print(f"  ✓ JSON saved to: {output_json}")

        if save_visualizations:
            self._save_visualizations()
            print(f"  ✓ Visualizations saved to: output/")

        print("\n" + "=" * 60)
        print("PIPELINE COMPLETE")
        print("=" * 60)

        return tablature

    def _convert_pdf(self) -> List[np.ndarray]:
        """Convert PDF to images."""
        converter = PDFConverter(self.pdf_path, dpi=self.dpi)
        return converter.convert_to_images()

    def _detect_staff_systems(self) -> List[List[StaffSystem]]:
        """Detect staff systems in all pages."""
        all_systems = []

        for page_num, image in enumerate(self.images):
            detector = StaffDetector(image)
            systems = detector.detect_staff_systems(min_line_length=200)
            all_systems.append(systems)

            print(f"  Page {page_num + 1}: {len(systems)} systems")

        return all_systems

    def _recognize_symbols(self) -> List[List[List[Symbol]]]:
        """Recognize symbols in all staff systems."""
        all_symbols = []

        for page_num, (image, systems) in enumerate(zip(self.images, self.staff_systems)):
            recognizer = SymbolRecognizer(image)
            page_symbols = []

            for system in systems:
                symbols = recognizer.recognize_symbols(system)
                page_symbols.append(symbols)

            all_symbols.append(page_symbols)

            total = sum(len(s) for s in page_symbols)
            print(f"  Page {page_num + 1}: {total} symbols")

        return all_symbols

    def _convert_to_tablature(self) -> BanjoTablature:
        """Convert detected symbols to structured tablature."""
        # Extract metadata (simplified for MVP)
        metadata = TablatureMetadata(
            title=self.pdf_path.stem.replace('_', ' ').title(),
            tuning="gDGBD",
            time_signature="4/4"
        )

        # Convert each staff system
        all_systems_data = []
        system_counter = 1

        for page_num, (systems, page_symbols) in enumerate(zip(self.staff_systems, self.symbols)):
            recognizer = SymbolRecognizer(self.images[page_num])

            for system, symbols in zip(systems, page_symbols):
                # Assign symbols to strings
                strings = recognizer.assign_symbols_to_strings(symbols, system)

                # Convert to notes
                notes = []
                for string_num, string_symbols in strings.items():
                    for symbol in string_symbols:
                        # Try to parse as fret number
                        try:
                            fret = int(symbol.text)
                            note = Note(
                                string=string_num,
                                fret=fret,
                                x_position=symbol.x
                            )
                            notes.append(note)
                        except ValueError:
                            # Not a number, might be technique or picking indicator
                            # For MVP, we'll skip non-numeric symbols
                            pass

                # Sort notes by x position
                notes.sort(key=lambda n: n.x_position)

                # For MVP, put all notes in a single measure
                # TODO: Implement measure detection based on bar lines
                measure = Measure(number=1, notes=notes)

                system_data = StaffSystemData(
                    system_number=system_counter,
                    measures=[measure],
                    y_position=system.top
                )
                all_systems_data.append(system_data)
                system_counter += 1

        tablature = BanjoTablature(
            metadata=metadata,
            systems=all_systems_data,
            page_count=len(self.images)
        )

        return tablature

    def _save_visualizations(self):
        """Save visualization images."""
        output_dir = Path('output')
        output_dir.mkdir(exist_ok=True)

        for page_num, (image, systems, page_symbols) in enumerate(zip(
            self.images, self.staff_systems, self.symbols
        )):
            # Visualize staff detection
            detector = StaffDetector(image)
            staff_vis = detector.visualize_detection(systems)
            staff_path = output_dir / f"page_{page_num + 1}_staffs.png"
            cv2.imwrite(str(staff_path), staff_vis)

            # Visualize symbol recognition
            recognizer = SymbolRecognizer(image)
            symbol_vis = recognizer.visualize_recognition(systems, page_symbols)
            symbol_path = output_dir / f"page_{page_num + 1}_symbols.png"
            cv2.imwrite(str(symbol_path), symbol_vis)


def main():
    """Run pipeline on example PDF."""
    pdf_path = '/Users/mike/workspace/pdf_to_tabledit/examples/red_haird_boy.pdf'
    output_json = '/Users/mike/workspace/pdf_to_tabledit/output/red_haird_boy.json'

    pipeline = TablaturePipeline(pdf_path, dpi=600)  # Higher DPI for better OCR
    tablature = pipeline.run(output_json=output_json, save_visualizations=True)

    # Print summary
    print(f"\nTablature Summary:")
    print(f"  Title: {tablature.metadata.title}")
    print(f"  Tuning: {tablature.metadata.tuning}")
    print(f"  Systems: {len(tablature.systems)}")

    total_notes = sum(
        len(measure.notes)
        for system in tablature.systems
        for measure in system.measures
    )
    print(f"  Total notes extracted: {total_notes}")

    if total_notes > 0:
        print(f"\n  First few notes:")
        first_system = tablature.systems[0]
        first_measure = first_system.measures[0]
        for i, note in enumerate(first_measure.notes[:10]):
            print(f"    Note {i + 1}: String {note.string + 1}, Fret {note.fret}")


if __name__ == '__main__':
    main()
