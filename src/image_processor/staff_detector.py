"""Detect staff lines in tablature images."""
import cv2
import numpy as np
from typing import List, Tuple, Dict, Any
from dataclasses import dataclass


@dataclass
class StaffLine:
    """Represents a single staff line."""
    y_position: float  # Average Y coordinate
    x_start: float     # Starting X coordinate
    x_end: float       # Ending X coordinate
    thickness: int     # Approximate line thickness


@dataclass
class StaffSystem:
    """Represents a complete 5-line staff system."""
    lines: List[StaffLine]  # Should contain 5 lines
    top: float             # Top boundary
    bottom: float          # Bottom boundary
    line_spacing: float    # Average spacing between lines


class StaffDetector:
    """Detect staff lines in tablature images using computer vision."""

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

    def detect_horizontal_lines(self, min_line_length: int = 200) -> List[Tuple[int, int, int, int]]:
        """
        Detect horizontal lines using Hough Transform.

        Args:
            min_line_length: Minimum length of line to detect (in pixels)

        Returns:
            List of lines as (x1, y1, x2, y2) tuples
        """
        # Apply binary threshold to get black lines on white background
        _, binary = cv2.threshold(self.gray, 127, 255, cv2.THRESH_BINARY_INV)

        # Apply morphological operations to enhance lines
        kernel = np.ones((1, 5), np.uint8)
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)

        # Detect edges
        edges = cv2.Canny(binary, 50, 150, apertureSize=3)

        # Detect lines using Probabilistic Hough Transform
        lines = cv2.HoughLinesP(
            edges,
            rho=1,
            theta=np.pi / 180,
            threshold=100,
            minLineLength=min_line_length,
            maxLineGap=20
        )

        if lines is None:
            return []

        # Filter for horizontal lines (allow small angle deviation)
        horizontal_lines = []
        for line in lines:
            x1, y1, x2, y2 = line[0]
            # Calculate angle
            if x2 - x1 != 0:
                angle = np.abs(np.arctan((y2 - y1) / (x2 - x1)) * 180 / np.pi)
            else:
                angle = 90

            # Keep lines that are nearly horizontal (within 5 degrees)
            if angle < 5:
                horizontal_lines.append((x1, y1, x2, y2))

        return horizontal_lines

    def cluster_lines_by_y(self, lines: List[Tuple[int, int, int, int]],
                          tolerance: int = 10) -> List[StaffLine]:
        """
        Group lines by similar Y-coordinates and merge them.

        Args:
            lines: List of line coordinates (x1, y1, x2, y2)
            tolerance: Maximum Y-distance to consider lines as same

        Returns:
            List of StaffLine objects representing merged lines
        """
        if not lines:
            return []

        # Calculate average Y position for each line
        line_data = []
        for x1, y1, x2, y2 in lines:
            avg_y = (y1 + y2) / 2
            line_data.append({
                'y': avg_y,
                'x1': x1,
                'x2': x2,
                'length': abs(x2 - x1)
            })

        # Sort by Y position
        line_data.sort(key=lambda l: l['y'])

        # Cluster lines with similar Y values
        clusters = []
        current_cluster = [line_data[0]]

        for line in line_data[1:]:
            if line['y'] - current_cluster[-1]['y'] <= tolerance:
                current_cluster.append(line)
            else:
                clusters.append(current_cluster)
                current_cluster = [line]

        # Don't forget last cluster
        if current_cluster:
            clusters.append(current_cluster)

        # Merge each cluster into a single StaffLine
        staff_lines = []
        for cluster in clusters:
            avg_y = np.mean([l['y'] for l in cluster])
            min_x = min([l['x1'] for l in cluster])
            max_x = max([l['x2'] for l in cluster])

            staff_lines.append(StaffLine(
                y_position=avg_y,
                x_start=min_x,
                x_end=max_x,
                thickness=2  # Approximate
            ))

        return staff_lines

    def identify_staff_systems(self, staff_lines: List[StaffLine],
                               expected_lines_per_staff: int = 5) -> List[StaffSystem]:
        """
        Group staff lines into complete staff systems (groups of 5 lines).

        Args:
            staff_lines: List of detected staff lines
            expected_lines_per_staff: Number of lines in each staff (5 for banjo tab)

        Returns:
            List of StaffSystem objects
        """
        if len(staff_lines) < expected_lines_per_staff:
            print(f"Warning: Only found {len(staff_lines)} lines, expected at least {expected_lines_per_staff}")
            return []

        # Calculate gaps between consecutive lines
        gaps = []
        for i in range(len(staff_lines) - 1):
            gap = staff_lines[i + 1].y_position - staff_lines[i].y_position
            gaps.append(gap)

        # Find where large gaps occur (indicates staff system boundaries)
        if not gaps:
            return []

        median_gap = np.median(gaps)
        large_gap_threshold = median_gap * 2  # Gaps between systems are typically much larger

        # Group lines into systems
        systems = []
        current_system_lines = [staff_lines[0]]

        for i in range(len(gaps)):
            if gaps[i] > large_gap_threshold or len(current_system_lines) >= expected_lines_per_staff:
                # End current system if it has the right number of lines
                if len(current_system_lines) == expected_lines_per_staff:
                    systems.append(self._create_staff_system(current_system_lines))
                current_system_lines = [staff_lines[i + 1]]
            else:
                current_system_lines.append(staff_lines[i + 1])

        # Don't forget the last system
        if len(current_system_lines) == expected_lines_per_staff:
            systems.append(self._create_staff_system(current_system_lines))

        return systems

    def _create_staff_system(self, lines: List[StaffLine]) -> StaffSystem:
        """Create a StaffSystem from a list of lines."""
        if not lines:
            raise ValueError("Cannot create staff system from empty lines")

        # Calculate average line spacing
        spacings = []
        for i in range(len(lines) - 1):
            spacings.append(lines[i + 1].y_position - lines[i].y_position)
        avg_spacing = np.mean(spacings) if spacings else 0

        return StaffSystem(
            lines=lines,
            top=lines[0].y_position,
            bottom=lines[-1].y_position,
            line_spacing=avg_spacing
        )

    def detect_staff_systems(self, min_line_length: int = 200) -> List[StaffSystem]:
        """
        Complete pipeline to detect all staff systems in the image.

        Args:
            min_line_length: Minimum length for line detection

        Returns:
            List of detected staff systems
        """
        # Step 1: Detect horizontal lines
        lines = self.detect_horizontal_lines(min_line_length)
        print(f"Detected {len(lines)} horizontal lines")

        # Step 2: Cluster and merge lines
        staff_lines = self.cluster_lines_by_y(lines)
        print(f"Merged into {len(staff_lines)} staff lines")

        # Step 3: Group into staff systems
        systems = self.identify_staff_systems(staff_lines)
        print(f"Identified {len(systems)} staff systems")

        return systems

    def visualize_detection(self, systems: List[StaffSystem]) -> np.ndarray:
        """
        Create a visualization of detected staff lines.

        Args:
            systems: List of detected staff systems

        Returns:
            Image with staff lines drawn
        """
        vis = self.original.copy()

        # Draw each staff system in a different color
        colors = [
            (255, 0, 0),    # Blue
            (0, 255, 0),    # Green
            (0, 0, 255),    # Red
            (255, 255, 0),  # Cyan
            (255, 0, 255),  # Magenta
        ]

        for i, system in enumerate(systems):
            color = colors[i % len(colors)]

            # Draw each line in the system
            for line in system.lines:
                cv2.line(
                    vis,
                    (int(line.x_start), int(line.y_position)),
                    (int(line.x_end), int(line.y_position)),
                    color,
                    2
                )

            # Draw bounding box for system
            x_start = int(min(l.x_start for l in system.lines))
            x_end = int(max(l.x_end for l in system.lines))
            cv2.rectangle(
                vis,
                (x_start, int(system.top - 10)),
                (x_end, int(system.bottom + 10)),
                color,
                1
            )

        return vis


def main():
    """Test staff line detection."""
    image_path = '/Users/mike/workspace/pdf_to_tabledit/output/images/page_1.png'

    # Load image
    img = cv2.imread(image_path)
    if img is None:
        print(f"Error: Could not load image from {image_path}")
        return

    print(f"Image shape: {img.shape}")
    print("\nDetecting staff lines...")

    # Detect staff systems
    detector = StaffDetector(img)
    systems = detector.detect_staff_systems(min_line_length=200)

    # Print results
    for i, system in enumerate(systems):
        print(f"\nStaff System {i + 1}:")
        print(f"  Lines: {len(system.lines)}")
        print(f"  Top: {system.top:.1f}, Bottom: {system.bottom:.1f}")
        print(f"  Line spacing: {system.line_spacing:.1f} pixels")
        for j, line in enumerate(system.lines):
            print(f"    Line {j + 1}: y={line.y_position:.1f}, x={line.x_start:.0f}-{line.x_end:.0f}")

    # Create visualization
    vis = detector.visualize_detection(systems)
    output_path = '/Users/mike/workspace/pdf_to_tabledit/output/staff_detection.png'
    cv2.imwrite(output_path, vis)
    print(f"\nVisualization saved to: {output_path}")


if __name__ == '__main__':
    main()
