"""
x12/parser.py
-------------
ANSI X12 EDI file parser.

Supports multi-transaction, multi-group envelopes.
Returns a structured dict with ISA/GS/ST metadata and segment data.

Author: Newton Boccia
GitHub: https://github.com/NewtonBoccia/edi-toolkit
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class X12Segment:
    """Represents a single X12 segment (e.g. BEG, N1, PO1...)"""
    id: str
    elements: list[str]

    def element(self, index: int, default: str = "") -> str:
        """Get element by 1-based position (EDI convention)."""
        try:
            return self.elements[index - 1]
        except IndexError:
            return default

    def __repr__(self):
        return f"<{self.id}: {self.elements}>"


@dataclass
class X12Transaction:
    """A single transaction set (ST...SE)."""
    transaction_set_id: str        # e.g. "850", "810", "856"
    control_number: str
    segments: list[X12Segment] = field(default_factory=list)

    def find(self, segment_id: str) -> list[X12Segment]:
        """Return all segments matching the given ID."""
        return [s for s in self.segments if s.id == segment_id]

    def find_first(self, segment_id: str) -> Optional[X12Segment]:
        """Return first matching segment or None."""
        results = self.find(segment_id)
        return results[0] if results else None


@dataclass
class X12Group:
    """A functional group (GS...GE) containing transactions."""
    functional_id: str
    sender: str
    receiver: str
    date: str
    time: str
    control_number: str
    transactions: list[X12Transaction] = field(default_factory=list)


@dataclass
class X12Interchange:
    """Top-level ISA...IEA envelope."""
    sender_id: str
    receiver_id: str
    date: str
    time: str
    control_number: str
    groups: list[X12Group] = field(default_factory=list)


class X12Parser:
    """
    Parse raw X12 EDI content into structured Python objects.

    Usage:
        parser = X12Parser()
        interchange = parser.parse(open("sample_850.edi").read())

        for group in interchange.groups:
            for tx in group.transactions:
                po_seg = tx.find_first("BEG")
                print(f"PO Number: {po_seg.element(3)}")
    """

    def parse(self, raw: str) -> X12Interchange:
        """Parse a raw X12 string and return an X12Interchange."""
        raw = raw.strip()

        if not raw.startswith("ISA"):
            raise ValueError("Input does not appear to be a valid X12 file (missing ISA segment).")

        # Detect delimiters from ISA header
        element_sep  = raw[3]         # Position 3 = element separator
        segment_term = raw[105]       # Position 105 = segment terminator
        sub_sep      = raw[104]       # Position 104 = sub-element separator

        # Split into raw segments
        raw_segments = [s.strip() for s in raw.split(segment_term) if s.strip()]

        interchange = None
        current_group = None
        current_tx = None

        for raw_seg in raw_segments:
            elements = raw_seg.split(element_sep)
            seg_id = elements[0].strip()
            seg_elements = elements[1:]

            seg = X12Segment(id=seg_id, elements=seg_elements)

            if seg_id == "ISA":
                interchange = X12Interchange(
                    sender_id      = seg.element(6).strip(),
                    receiver_id    = seg.element(8).strip(),
                    date           = seg.element(9),
                    time           = seg.element(10),
                    control_number = seg.element(13),
                )

            elif seg_id == "GS" and interchange:
                current_group = X12Group(
                    functional_id  = seg.element(1),
                    sender         = seg.element(2),
                    receiver       = seg.element(3),
                    date           = seg.element(4),
                    time           = seg.element(5),
                    control_number = seg.element(6),
                )
                interchange.groups.append(current_group)

            elif seg_id == "ST" and current_group is not None:
                current_tx = X12Transaction(
                    transaction_set_id = seg.element(1),
                    control_number     = seg.element(2),
                )
                current_group.transactions.append(current_tx)

            elif seg_id == "SE":
                current_tx = None

            elif seg_id == "GE":
                current_group = None

            elif seg_id == "IEA":
                pass  # End of interchange

            else:
                if current_tx is not None:
                    current_tx.segments.append(seg)

        if interchange is None:
            raise ValueError("Failed to parse ISA segment — invalid X12 structure.")

        return interchange

    def parse_file(self, filepath: str) -> X12Interchange:
        """Convenience method: parse directly from a file path."""
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            return self.parse(f.read())
