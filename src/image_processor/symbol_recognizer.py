"""Recognize numbers and symbols in tablature using OCR."""
import cv2
import numpy as np
import pytesseract
from typing import List, Dict, Any, Tuple
from dataclasses import dataclass

# Handle imports for both module and standalone execution
try:
    from .staff_detector import StaffSystem
except ImportError:
    from staff_detector import StaffSystem


@dataclass
class Symbol:
    """Represents a recognized symbol (number or character)."""
    text: str          # The recognized character/number
    x: float           # X coordinate (center)
    y: float           # Y coordinate (center)
    width: float       # Bounding box width
    height: float      # Bounding box height
    confidence: float  # OCR confidence (0-100)


class SymbolRecognizer:
    """Recognize numbers and symbols using Tesseract OCR."""

    def __init__(self, image: np.ndarray):
        """
        Initialize with an image.

        Args:
            image: BGR or grayscale image as numpy array
        """
        self.original = image.copy()
        # Convert to grayscale if needed
        if len(image.shape) == 3:
            self.gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            self.gray = image.copy()

    def remove_staff_lines(self, roi: np.ndarray, system: StaffSystem,
                          y_offset: int) -> np.ndarray:
        """
        Remove staff lines from ROI to improve OCR.

        Args:
            roi: Region of interest
            system: StaffSystem containing line positions
            y_offset: Y offset of ROI in original image

        Returns:
            Image with staff lines removed
        """
        result = roi.copy()

        # For each staff line
        for line in system.lines:
            # Calculate line position in ROI coordinates
            line_y = int(line.y_position - y_offset)

            # Skip if line is outside ROI
            if line_y < 0 or line_y >= roi.shape[0]:
                continue

            # Remove line by setting pixels to white (background)
            # Use thickness of 3 pixels to ensure complete removal
            thickness = 3
            y_start = max(0, line_y - thickness // 2)
            y_end = min(roi.shape[0], line_y + thickness // 2 + 1)
            result[y_start:y_end, :] = 255

        return result

    def preprocess_for_ocr(self, roi: np.ndarray, system: StaffSystem = None,
                          y_offset: int = 0, remove_lines: bool = False) -> np.ndarray:
        """
        Preprocess image region for better OCR results.

        Args:
            roi: Region of interest to process
            system: Optional StaffSystem for staff line removal
            y_offset: Y offset if removing staff lines
            remove_lines: Whether to remove staff lines (can hurt accuracy)

        Returns:
            Processed image
        """
        # Convert to grayscale if needed
        if len(roi.shape) == 3:
            gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        else:
            gray = roi.copy()

        # Simple Otsu threshold works well for clean PDFs
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

        # Invert so numbers are black on white background
        binary = cv2.bitwise_not(binary)

        # Remove staff lines if requested (experimental)
        if remove_lines and system is not None:
            binary = self.remove_staff_lines(binary, system, y_offset)

        return binary

    def extract_roi_for_system(self, system: StaffSystem, padding: int = 50) -> np.ndarray:
        """
        Extract region of interest containing a staff system.

        Args:
            system: StaffSystem to extract
            padding: Pixels to include above and below staff

        Returns:
            Cropped image region
        """
        x_start = int(min(line.x_start for line in system.lines))
        x_end = int(max(line.x_end for line in system.lines))
        y_start = max(0, int(system.top - padding))
        y_end = min(self.gray.shape[0], int(system.bottom + padding))

        return self.gray[y_start:y_end, x_start:x_end]

    def recognize_symbols(self, system: StaffSystem,
                         allowed_chars: str = '0123456789tihmprHPSs',
                         debug: bool = False) -> List[Symbol]:
        """
        Recognize all symbols in a staff system.

        Args:
            system: StaffSystem to analyze
            allowed_chars: Characters to whitelist in OCR
            debug: Save debug images showing preprocessing

        Returns:
            List of recognized symbols
        """
        # Extract ROI for this system
        padding = 100
        roi = self.extract_roi_for_system(system, padding=padding)

        # Calculate offsets for converting ROI coordinates to original image coordinates
        x_offset = int(min(line.x_start for line in system.lines))
        y_offset = max(0, int(system.top - padding))

        # Scale up the ROI for better OCR (2x scale - we're already at high DPI)
        scale_factor = 2.0
        scaled_roi = cv2.resize(roi, None, fx=scale_factor, fy=scale_factor, interpolation=cv2.INTER_CUBIC)

        # Try OCR with improved preprocessing (no line removal for better accuracy)
        processed = self.preprocess_for_ocr(scaled_roi, system=system, y_offset=y_offset, remove_lines=False)

        # Save debug image if requested
        if debug:
            cv2.imwrite(f'output/debug_system_{int(system.top)}_roi.png', roi)
            cv2.imwrite(f'output/debug_system_{int(system.top)}_preprocessed.png', processed)

        # Try multiple OCR configurations and combine results
        symbols_dict = {}  # Use dict to deduplicate by position

        # Config 1: PSM 11 (sparse text)
        custom_config = f'--psm 11 --oem 3 -c tessedit_char_whitelist={allowed_chars}'
        ocr_data1 = pytesseract.image_to_data(
            processed,
            config=custom_config,
            output_type=pytesseract.Output.DICT
        )
        self._extract_symbols_from_ocr(ocr_data1, x_offset, y_offset, symbols_dict, scale_factor)

        # Config 2: PSM 6 (uniform block of text)
        custom_config = f'--psm 6 --oem 3 -c tessedit_char_whitelist={allowed_chars}'
        ocr_data2 = pytesseract.image_to_data(
            processed,
            config=custom_config,
            output_type=pytesseract.Output.DICT
        )
        self._extract_symbols_from_ocr(ocr_data2, x_offset, y_offset, symbols_dict, scale_factor)

        # Convert dict to list and post-process
        symbols = list(symbols_dict.values())
        return self._post_process_symbols(symbols)

    def _extract_symbols_from_ocr(self, ocr_data: Dict, x_offset: int, y_offset: int,
                                  symbols_dict: Dict[str, Symbol], scale_factor: float = 1.0,
                                  conf_threshold: int = 15):
        """
        Extract symbols from OCR data and add to symbols dictionary.

        Args:
            ocr_data: Tesseract OCR output dictionary
            x_offset: X offset to add to coordinates
            y_offset: Y offset to add to coordinates
            symbols_dict: Dictionary to store symbols (keyed by position for dedup)
            scale_factor: Scale factor applied to image before OCR
            conf_threshold: Minimum confidence to accept
        """
        n_boxes = len(ocr_data['text'])

        for i in range(n_boxes):
            text = ocr_data['text'][i].strip()
            conf = int(ocr_data['conf'][i])

            # Skip empty text or low confidence
            if not text or conf < conf_threshold:
                continue

            # Get bounding box (scale back from enlarged image)
            x = (ocr_data['left'][i] / scale_factor) + x_offset
            y = (ocr_data['top'][i] / scale_factor) + y_offset
            w = ocr_data['width'][i] / scale_factor
            h = ocr_data['height'][i] / scale_factor

            # Calculate center point
            center_x = x + w / 2
            center_y = y + h / 2

            # Use position as key for deduplication (round to nearest 5 pixels)
            key = f"{int(center_x // 5 * 5)}_{int(center_y // 5 * 5)}"

            # Keep symbol with higher confidence if duplicate
            if key not in symbols_dict or conf > symbols_dict[key].confidence:
                symbols_dict[key] = Symbol(
                    text=text,
                    x=center_x,
                    y=center_y,
                    width=w,
                    height=h,
                    confidence=conf
                )

    def _post_process_symbols(self, symbols: List[Symbol]) -> List[Symbol]:
        """
        Post-process recognized symbols to filter out errors.

        Args:
            symbols: Raw OCR results

        Returns:
            Filtered list of valid symbols
        """
        filtered = []

        for symbol in symbols:
            # Check if it's a number
            if symbol.text.isdigit():
                fret = int(symbol.text)
                # Filter out invalid fret numbers (banjos typically have 22-24 frets)
                if fret > 24:
                    continue
            # Check if it's a valid technique/picking indicator
            elif symbol.text.lower() not in ['t', 'i', 'm', 'r', 'h', 'p', 's']:
                # Skip unrecognized symbols
                continue

            filtered.append(symbol)

        return filtered

    def assign_symbols_to_strings(self, symbols: List[Symbol],
                                  system: StaffSystem) -> Dict[int, List[Symbol]]:
        """
        Assign each symbol to its closest staff line (string).

        Args:
            symbols: List of recognized symbols
            system: StaffSystem containing staff lines

        Returns:
            Dictionary mapping string number (0-4) to list of symbols
        """
        strings = {i: [] for i in range(len(system.lines))}

        for symbol in symbols:
            # Find closest staff line
            distances = [abs(symbol.y - line.y_position) for line in system.lines]
            closest_string = int(np.argmin(distances))

            # Only assign if reasonably close (within half the line spacing)
            if distances[closest_string] < system.line_spacing / 2:
                strings[closest_string].append(symbol)

        # Sort symbols on each string by X position (left to right)
        for string_num in strings:
            strings[string_num].sort(key=lambda s: s.x)

        return strings

    def visualize_recognition(self, systems: List[StaffSystem],
                            all_symbols: List[List[Symbol]]) -> np.ndarray:
        """
        Create a visualization of recognized symbols.

        Args:
            systems: List of staff systems
            all_symbols: List of symbol lists (one per system)

        Returns:
            Image with symbols highlighted
        """
        vis = self.original.copy()

        for system_symbols in all_symbols:
            for symbol in system_symbols:
                # Draw bounding box
                x1 = int(symbol.x - symbol.width / 2)
                y1 = int(symbol.y - symbol.height / 2)
                x2 = int(symbol.x + symbol.width / 2)
                y2 = int(symbol.y + symbol.height / 2)

                cv2.rectangle(vis, (x1, y1), (x2, y2), (0, 255, 0), 2)

                # Put text label
                label = f"{symbol.text} ({symbol.confidence}%)"
                cv2.putText(
                    vis,
                    label,
                    (x1, y1 - 5),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (0, 255, 0),
                    1
                )

        return vis


def main():
    """Test symbol recognition."""
    try:
        from .staff_detector import StaffDetector
    except ImportError:
        from staff_detector import StaffDetector

    image_path = '/Users/mike/workspace/pdf_to_tabledit/output/images/page_1.png'

    # Load image
    img = cv2.imread(image_path)
    if img is None:
        print(f"Error: Could not load image from {image_path}")
        return

    print("Detecting staff systems...")
    detector = StaffDetector(img)
    systems = detector.detect_staff_systems(min_line_length=200)
    print(f"Found {len(systems)} staff systems\n")

    print("Recognizing symbols...")
    recognizer = SymbolRecognizer(img)

    all_symbols = []
    for i, system in enumerate(systems):
        print(f"\nStaff System {i + 1}:")
        symbols = recognizer.recognize_symbols(system)
        print(f"  Recognized {len(symbols)} symbols")

        # Assign to strings
        strings = recognizer.assign_symbols_to_strings(symbols, system)

        for string_num in range(len(system.lines)):
            string_symbols = strings[string_num]
            if string_symbols:
                symbol_texts = [s.text for s in string_symbols]
                print(f"    String {string_num + 1} ({len(string_symbols)} symbols): {' '.join(symbol_texts)}")

        all_symbols.append(symbols)

    # Create visualization
    vis = recognizer.visualize_recognition(systems, all_symbols)
    output_path = '/Users/mike/workspace/pdf_to_tabledit/output/symbol_recognition.png'
    cv2.imwrite(output_path, vis)
    print(f"\nVisualization saved to: {output_path}")


if __name__ == '__main__':
    main()
