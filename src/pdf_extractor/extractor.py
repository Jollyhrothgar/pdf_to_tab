"""PDF text and structure extraction for banjo tablature."""
import pdfplumber
from typing import Dict, List, Any
from pathlib import Path


class TablatureExtractor:
    """Extract tablature data from PDF files."""

    def __init__(self, pdf_path: str):
        """Initialize with path to PDF file."""
        self.pdf_path = Path(pdf_path)

    def extract_text_with_positions(self) -> List[Dict[str, Any]]:
        """Extract all text elements with their positions."""
        elements = []

        with pdfplumber.open(self.pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages, start=1):
                # Extract words with their bounding boxes
                words = page.extract_words()

                for word in words:
                    elements.append({
                        'page': page_num,
                        'text': word['text'],
                        'x0': word['x0'],
                        'x1': word['x1'],
                        'top': word['top'],
                        'bottom': word['bottom'],
                    })

        return elements

    def extract_metadata(self, elements: List[Dict[str, Any]]) -> Dict[str, str]:
        """Extract metadata from positioned text elements."""
        metadata = {
            'title': '',
            'arranger': '',
            'key': '',
            'capo': '',
        }

        # Sort by vertical position to process top to bottom
        sorted_elements = sorted(elements, key=lambda e: e['top'])

        for elem in sorted_elements:
            text = elem['text']

            # Look for key information
            if text.startswith('Key of'):
                metadata['key'] = text
            elif text.startswith('capo'):
                metadata['capo'] = text
            elif 'arranged by' in text.lower() or '©' in text:
                metadata['arranger'] = text
            # Title is usually one of the first larger text elements
            elif not metadata['title'] and len(text) > 3 and text[0].isupper():
                # Simple heuristic: title is near the top
                if elem['top'] < 150:
                    metadata['title'] = text

        return metadata

    def group_by_lines(self, elements: List[Dict[str, Any]],
                       tolerance: float = 3.0) -> List[List[Dict[str, Any]]]:
        """Group text elements by horizontal lines (same y-coordinate)."""
        if not elements:
            return []

        # Sort by vertical position
        sorted_elements = sorted(elements, key=lambda e: e['top'])

        lines = []
        current_line = [sorted_elements[0]]

        for elem in sorted_elements[1:]:
            # If element is on roughly the same horizontal line
            if abs(elem['top'] - current_line[0]['top']) <= tolerance:
                current_line.append(elem)
            else:
                # Sort current line by horizontal position
                current_line.sort(key=lambda e: e['x0'])
                lines.append(current_line)
                current_line = [elem]

        # Add the last line
        if current_line:
            current_line.sort(key=lambda e: e['x0'])
            lines.append(current_line)

        return lines

    def extract_tablature_lines(self, lines: List[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """Identify and extract tablature notation lines."""
        tab_lines = []

        for line in lines:
            # Check if line contains mostly numbers and picking indicators (t, i, m)
            line_text = [elem['text'] for elem in line]

            # Count numeric and picking notation elements
            numeric_count = sum(1 for text in line_text if text.isdigit())
            picking_count = sum(1 for text in line_text if text.lower() in ['t', 'i', 'm', 'r'])

            # If line contains mostly tablature elements
            if numeric_count > 0 or picking_count > 0:
                tab_lines.append({
                    'y_position': line[0]['top'],
                    'elements': line
                })

        return tab_lines

    def analyze_pdf(self) -> Dict[str, Any]:
        """Perform complete analysis of PDF tablature."""
        elements = self.extract_text_with_positions()
        metadata = self.extract_metadata(elements)
        lines = self.group_by_lines(elements)
        tab_lines = self.extract_tablature_lines(lines)

        return {
            'metadata': metadata,
            'all_elements': elements,
            'grouped_lines': lines,
            'tablature_lines': tab_lines,
            'total_elements': len(elements),
            'total_lines': len(lines),
        }


def main():
    """Test the extractor with the example PDF."""
    import json

    pdf_path = '/Users/mike/workspace/pdf_to_tabledit/examples/red_haird_boy.pdf'
    extractor = TablatureExtractor(pdf_path)

    analysis = extractor.analyze_pdf()

    print("=" * 60)
    print("METADATA:")
    print("=" * 60)
    print(json.dumps(analysis['metadata'], indent=2))

    print("\n" + "=" * 60)
    print(f"STATISTICS:")
    print("=" * 60)
    print(f"Total text elements: {analysis['total_elements']}")
    print(f"Total lines: {analysis['total_lines']}")
    print(f"Tablature lines: {len(analysis['tablature_lines'])}")

    print("\n" + "=" * 60)
    print("FIRST 10 TEXT ELEMENTS (with positions):")
    print("=" * 60)
    for elem in analysis['all_elements'][:10]:
        print(f"'{elem['text']}' at x={elem['x0']:.1f}, y={elem['top']:.1f}")

    print("\n" + "=" * 60)
    print("SAMPLE TABLATURE LINES:")
    print("=" * 60)
    for i, tab_line in enumerate(analysis['tablature_lines'][:3]):
        print(f"\nLine {i+1} (y={tab_line['y_position']:.1f}):")
        line_text = " ".join([elem['text'] for elem in tab_line['elements']])
        print(f"  {line_text}")


if __name__ == '__main__':
    main()
