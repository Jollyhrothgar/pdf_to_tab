"""Parse extracted PDF elements into structured tablature data."""
from typing import Dict, List, Any, Tuple
from collections import defaultdict


class TablatureParser:
    """Parse positioned text elements into structured tablature."""

    def __init__(self, elements: List[Dict[str, Any]], metadata: Dict[str, str]):
        """Initialize parser with extracted elements and metadata."""
        self.elements = elements
        self.metadata = metadata
        self.string_positions = []  # Y-coordinates of tablature strings
        self.measures = []

    def identify_string_positions(self, tab_elements: List[Dict[str, Any]],
                                   max_strings: int = 5) -> List[float]:
        """Identify the Y-positions that represent tablature strings."""
        # Collect Y-positions of numeric elements (fret numbers)
        numeric_elements = [
            elem for elem in tab_elements
            if elem['text'].isdigit()
        ]

        if not numeric_elements:
            return []

        # Group by Y-position with tolerance
        y_positions = [elem['top'] for elem in numeric_elements]
        y_clusters = self._cluster_positions(y_positions, tolerance=3.0)

        # Return up to max_strings most common Y-positions
        return sorted(y_clusters)[:max_strings]

    def _cluster_positions(self, positions: List[float],
                          tolerance: float = 3.0) -> List[float]:
        """Cluster similar positions together."""
        if not positions:
            return []

        sorted_positions = sorted(positions)
        clusters = []
        current_cluster = [sorted_positions[0]]

        for pos in sorted_positions[1:]:
            if pos - current_cluster[-1] <= tolerance:
                current_cluster.append(pos)
            else:
                # Save average of current cluster
                clusters.append(sum(current_cluster) / len(current_cluster))
                current_cluster = [pos]

        # Don't forget the last cluster
        if current_cluster:
            clusters.append(sum(current_cluster) / len(current_cluster))

        return clusters

    def assign_to_strings(self, elements: List[Dict[str, Any]],
                         string_positions: List[float]) -> Dict[int, List[Dict]]:
        """Assign elements to their corresponding string based on Y-position."""
        strings = defaultdict(list)

        for elem in elements:
            # Find closest string position
            if string_positions:
                closest_string = min(
                    range(len(string_positions)),
                    key=lambda i: abs(elem['top'] - string_positions[i])
                )

                # Only assign if reasonably close (within 5 units)
                if abs(elem['top'] - string_positions[closest_string]) < 5:
                    strings[closest_string].append(elem)

        return strings

    def group_by_measures(self, elements: List[Dict[str, Any]],
                         measure_width: float = 150.0) -> List[List[Dict]]:
        """Group elements into measures based on horizontal position."""
        if not elements:
            return []

        # Sort by horizontal position
        sorted_elements = sorted(elements, key=lambda e: e['x0'])

        measures = []
        current_measure = [sorted_elements[0]]
        measure_start_x = sorted_elements[0]['x0']

        for elem in sorted_elements[1:]:
            # If element is far enough from measure start, begin new measure
            if elem['x0'] - measure_start_x > measure_width:
                measures.append(current_measure)
                current_measure = [elem]
                measure_start_x = elem['x0']
            else:
                current_measure.append(elem)

        # Add last measure
        if current_measure:
            measures.append(current_measure)

        return measures

    def parse_to_structure(self) -> Dict[str, Any]:
        """Parse elements into structured tablature representation."""
        # Filter to numeric and picking notation elements
        tab_elements = [
            elem for elem in self.elements
            if (elem['text'].isdigit() or
                elem['text'].lower() in ['t', 'i', 'm', 'r'])
        ]

        # Identify chord symbols (single uppercase letters at top)
        chord_elements = [
            elem for elem in self.elements
            if (elem['text'].isupper() and
                len(elem['text']) == 1 and
                elem['text'].isalpha() and
                elem['top'] < 100)  # Above tablature
        ]

        # Identify string positions
        self.string_positions = self.identify_string_positions(tab_elements)

        # Assign elements to strings
        strings_dict = self.assign_to_strings(tab_elements, self.string_positions)

        # Build structured output
        structure = {
            'metadata': self.metadata,
            'tuning': 'Unknown',  # Need to infer or extract
            'string_count': len(self.string_positions),
            'string_positions': self.string_positions,
            'chords': chord_elements,
            'strings': {},
            'raw_elements': tab_elements,
        }

        for string_num, elements in strings_dict.items():
            structure['strings'][string_num] = sorted(elements, key=lambda e: e['x0'])

        return structure

    def to_json_representation(self, structure: Dict[str, Any]) -> Dict[str, Any]:
        """Convert structure to clean JSON representation."""
        json_data = {
            'metadata': {
                'title': structure['metadata'].get('title', ''),
                'arranger': structure['metadata'].get('arranger', ''),
                'key': structure['metadata'].get('key', ''),
                'capo': structure['metadata'].get('capo', ''),
                'tuning': structure.get('tuning', 'Unknown'),
                'stringCount': structure.get('string_count', 0),
            },
            'tablature': []
        }

        # For now, just preserve the raw structure
        # We'll refine this as we better understand the format
        json_data['tablature'] = {
            'strings': structure['strings'],
            'chords': structure['chords'],
        }

        return json_data


def main():
    """Test the parser."""
    import json
    from pdf_extractor.extractor import TablatureExtractor

    pdf_path = '/Users/mike/workspace/pdf_to_tabledit/examples/red_haird_boy.pdf'
    extractor = TablatureExtractor(pdf_path)
    analysis = extractor.analyze_pdf()

    parser = TablatureParser(analysis['all_elements'], analysis['metadata'])
    structure = parser.parse_to_structure()

    print("=" * 60)
    print("PARSED STRUCTURE:")
    print("=" * 60)
    print(f"String count: {structure['string_count']}")
    print(f"String Y-positions: {structure['string_positions']}")
    print(f"\nChords found: {len(structure['chords'])}")
    print(f"First few chords: {[c['text'] for c in structure['chords'][:10]]}")

    print(f"\nElements per string:")
    for string_num in sorted(structure['strings'].keys()):
        elements = structure['strings'][string_num]
        print(f"  String {string_num}: {len(elements)} elements")
        if elements:
            sample = ' '.join([e['text'] for e in elements[:10]])
            print(f"    Sample: {sample}")

    # Convert to JSON
    json_repr = parser.to_json_representation(structure)
    print("\n" + "=" * 60)
    print("JSON REPRESENTATION (metadata):")
    print("=" * 60)
    print(json.dumps(json_repr['metadata'], indent=2))


if __name__ == '__main__':
    main()
