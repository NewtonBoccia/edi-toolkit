"""
edifact/parser.py
-----------------
UN/EDIFACT message parser.

Handles standard UNB/UNG/UNH envelopes.
Supports ORDERS, DESADV, INVOIC, ORDRSP and others.

Author: Newton Boccia
GitHub: https://github.com/NewtonBoccia/edi-toolkit
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional


# Default EDIFACT delimiters (UNA segment defines these)
DEFAULT_DELIMITERS = {
    "component_sep": ":",
    "element_sep":   "+",
    "decimal_mark":  ".",
    "release_char":  "?",
    "segment_term":  "'",
}


@dataclass
class EdifactSegment:
    """Represents a single EDIFACT segment (e.g. BGM, NAD, LIN...)"""
    tag: str
    elements: list[list[str]]   # elements[i][j] = composite component

    def element(self, pos: int, comp: int = 1, default: str = "") -> str:
        """
        Get element value.
        pos  = 1-based element position
        comp = 1-based composite component (default 1)
        """
        try:
            el = self.elements[pos - 1]
            return el[comp - 1] if isinstance(el, list) else el
        except (IndexError, TypeError):
            return default

    def __repr__(self):
        return f"<{self.tag}: {self.elements}>"


@dataclass
class EdifactMessage:
    """A single EDIFACT message (UNH...UNT)."""
    message_type: str       # e.g. ORDERS, DESADV, INVOIC
    message_version: str
    control_reference: str
    segments: list[EdifactSegment] = field(default_factory=list)

    def find(self, tag: str) -> list[EdifactSegment]:
        return [s for s in self.segments if s.tag == tag]

    def find_first(self, tag: str) -> Optional[EdifactSegment]:
        results = self.find(tag)
        return results[0] if results else None


@dataclass
class EdifactGroup:
    """Functional group UNG...UNE (optional in EDIFACT)."""
    messages: list[EdifactMessage] = field(default_factory=list)


@dataclass
class EdifactInterchange:
    """Top-level UNB...UNZ envelope."""
    sender: str
    receiver: str
    date: str
    time: str
    control_reference: str
    messages: list[EdifactMessage] = field(default_factory=list)


class EdifactParser:
    """
    Parse raw EDIFACT content into structured Python objects.

    Usage:
        parser = EdifactParser()
        interchange = parser.parse(open("orders.edi").read())

        for msg in interchange.messages:
            bgm = msg.find_first("BGM")
            print(f"Document number: {bgm.element(2)}")
    """

    def parse(self, raw: str) -> EdifactInterchange:
        raw = raw.strip()
        delimiters = dict(DEFAULT_DELIMITERS)

        # Parse UNA service string advice if present
        if raw.startswith("UNA"):
            una = raw[3:9]
            delimiters["component_sep"] = una[0]
            delimiters["element_sep"]   = una[1]
            delimiters["decimal_mark"]  = una[2]
            delimiters["release_char"]  = una[3]
            delimiters["segment_term"]  = una[5]
            raw = raw[9:]

        seg_term    = delimiters["segment_term"]
        elem_sep    = delimiters["element_sep"]
        comp_sep    = delimiters["component_sep"]
        release     = delimiters["release_char"]

        raw_segments = self._split_segments(raw, seg_term, release)

        interchange = None
        current_msg = None

        for raw_seg in raw_segments:
            tag, elements = self._parse_segment(raw_seg, elem_sep, comp_sep)

            if tag == "UNB":
                sender   = elements[1][0] if elements[1] else ""
                receiver = elements[2][0] if elements[2] else ""
                date_el  = elements[3] if len(elements) > 3 else ["", ""]
                ctrl_ref = elements[4][0] if len(elements) > 4 else ""
                interchange = EdifactInterchange(
                    sender            = sender,
                    receiver          = receiver,
                    date              = date_el[0] if date_el else "",
                    time              = date_el[1] if len(date_el) > 1 else "",
                    control_reference = ctrl_ref,
                )

            elif tag == "UNH" and interchange:
                msg_ref  = elements[0][0] if elements[0] else ""
                msg_id   = elements[1] if len(elements) > 1 else []
                msg_type = msg_id[0] if msg_id else ""
                msg_ver  = f"{msg_id[1] if len(msg_id) > 1 else ''}:{msg_id[2] if len(msg_id) > 2 else ''}"
                current_msg = EdifactMessage(
                    message_type      = msg_type,
                    message_version   = msg_ver,
                    control_reference = msg_ref,
                )
                interchange.messages.append(current_msg)

            elif tag == "UNT":
                current_msg = None

            elif tag == "UNZ":
                pass

            else:
                if current_msg is not None:
                    seg = EdifactSegment(tag=tag, elements=elements)
                    current_msg.segments.append(seg)

        if interchange is None:
            raise ValueError("No UNB segment found — not a valid EDIFACT interchange.")

        return interchange

    def parse_file(self, filepath: str) -> EdifactInterchange:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            return self.parse(f.read())

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _split_segments(self, raw: str, seg_term: str, release: str) -> list[str]:
        """Split raw EDI string into segments, respecting release character."""
        segments = []
        current = []
        i = 0
        while i < len(raw):
            char = raw[i]
            if char == release and i + 1 < len(raw):
                current.append(raw[i + 1])
                i += 2
                continue
            if char == seg_term:
                seg = "".join(current).strip()
                if seg:
                    segments.append(seg)
                current = []
            else:
                current.append(char)
            i += 1
        return segments

    def _parse_segment(self, raw_seg: str, elem_sep: str, comp_sep: str):
        """Parse a raw segment string into (tag, elements)."""
        parts = raw_seg.split(elem_sep)
        tag = parts[0].strip()
        elements = []
        for part in parts[1:]:
            components = part.split(comp_sep)
            elements.append(components if len(components) > 1 else components)
        return tag, elements
