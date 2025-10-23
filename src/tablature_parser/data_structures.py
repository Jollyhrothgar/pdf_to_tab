"""Data structures for representing banjo tablature."""
from dataclasses import dataclass, field, asdict
from typing import List, Optional, Dict, Any
import json


@dataclass
class Note:
    """Represents a single note in tablature."""
    string: int                  # String number (0-4, where 0 is highest pitch)
    fret: int                    # Fret number
    x_position: float            # Horizontal position in image
    technique: Optional[str] = None  # H, P, S, etc.
    right_hand: Optional[str] = None  # t, i, m, r
    duration: Optional[str] = None   # For future rhythm support


@dataclass
class Measure:
    """Represents a measure of tablature."""
    number: int                  # Measure number
    notes: List[Note] = field(default_factory=list)
    chord: Optional[str] = None  # Chord symbol above measure
    time_signature: Optional[str] = None


@dataclass
class StaffSystemData:
    """Represents a complete staff system (5 lines)."""
    system_number: int
    measures: List[Measure] = field(default_factory=list)
    y_position: float = 0.0      # Vertical position in image


@dataclass
class TablatureMetadata:
    """Metadata about the tablature."""
    title: str = ""
    arranger: str = ""
    composer: str = ""
    key: str = ""
    capo: str = ""
    tuning: str = "gDGBD"        # Default open G tuning
    tempo: Optional[int] = None
    time_signature: str = "4/4"


@dataclass
class BanjoTablature:
    """Complete banjo tablature document."""
    metadata: TablatureMetadata
    systems: List[StaffSystemData] = field(default_factory=list)
    page_count: int = 1

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)

    def to_json(self, indent: int = 2) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), indent=indent)

    def save_json(self, filepath: str):
        """Save to JSON file."""
        with open(filepath, 'w') as f:
            f.write(self.to_json())

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'BanjoTablature':
        """Create from dictionary."""
        metadata = TablatureMetadata(**data.get('metadata', {}))

        systems = []
        for sys_data in data.get('systems', []):
            measures = []
            for meas_data in sys_data.get('measures', []):
                notes = [Note(**n) for n in meas_data.get('notes', [])]
                measure = Measure(
                    number=meas_data['number'],
                    notes=notes,
                    chord=meas_data.get('chord'),
                    time_signature=meas_data.get('time_signature')
                )
                measures.append(measure)

            system = StaffSystemData(
                system_number=sys_data['system_number'],
                measures=measures,
                y_position=sys_data.get('y_position', 0.0)
            )
            systems.append(system)

        return cls(
            metadata=metadata,
            systems=systems,
            page_count=data.get('page_count', 1)
        )

    @classmethod
    def from_json(cls, filepath: str) -> 'BanjoTablature':
        """Load from JSON file."""
        with open(filepath, 'r') as f:
            data = json.load(f)
        return cls.from_dict(data)


def create_example_tablature() -> BanjoTablature:
    """Create an example tablature for testing."""
    metadata = TablatureMetadata(
        title="Red-Haired Boy",
        arranger="Jack Tuttle",
        key="Key of A",
        capo="capo 2",
        tuning="gDGBD"
    )

    # Create a simple example with a few notes
    notes = [
        Note(string=2, fret=0, x_position=100),
        Note(string=1, fret=2, x_position=150),
        Note(string=0, fret=0, x_position=200),
    ]

    measure = Measure(number=1, notes=notes, chord="G")
    system = StaffSystemData(system_number=1, measures=[measure])

    tablature = BanjoTablature(
        metadata=metadata,
        systems=[system]
    )

    return tablature


def main():
    """Test data structures."""
    # Create example
    tab = create_example_tablature()

    # Convert to JSON
    json_str = tab.to_json()
    print("Example Tablature JSON:")
    print(json_str)

    # Save to file
    output_path = '/Users/mike/workspace/pdf_to_tabledit/output/example_tablature.json'
    tab.save_json(output_path)
    print(f"\nSaved to: {output_path}")

    # Load from file
    loaded_tab = BanjoTablature.from_json(output_path)
    print(f"\nLoaded tablature: {loaded_tab.metadata.title}")
    print(f"Systems: {len(loaded_tab.systems)}")
    print(f"Notes in first measure: {len(loaded_tab.systems[0].measures[0].notes)}")


if __name__ == '__main__':
    main()
