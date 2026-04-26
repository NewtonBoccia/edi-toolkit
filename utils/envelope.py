"""
utils/envelope.py
-----------------
Generate X12 ISA/GS/ST envelope wrappers around transaction content.

Useful for building outbound EDI files programmatically.

Author: Newton Boccia
GitHub: https://github.com/NewtonBoccia/edi-toolkit
"""

from __future__ import annotations
from datetime import datetime


class X12EnvelopeBuilder:
    """
    Build a complete X12 interchange envelope.

    Usage:
        builder = X12EnvelopeBuilder(
            sender_id="MYCOMPANY",
            receiver_id="PARTNER",
            functional_id="PO",        # PO=850, IN=810, SH=856
            transaction_set_id="850",
        )

        body = (
            "BEG*00*SA*PO-001**20240101~"
            "N1*BY*BUYER CORP*92*12345~"
            "PO1*1*10*EA*99.50**IN*ABC-001~"
            "CTT*1~"
        )

        edi = builder.wrap(body)
        print(edi)
    """

    FUNCTIONAL_ID_MAP = {
        "850": "PO",   # Purchase Order
        "810": "IN",   # Invoice
        "856": "SH",   # Ship Notice
        "214": "QM",   # Transportation Status
        "997": "FA",   # Functional Acknowledgement
        "820": "RA",   # Payment Order
    }

    def __init__(
        self,
        sender_id: str,
        receiver_id: str,
        transaction_set_id: str,
        functional_id: str = "",
        isa_qualifier_sender: str = "ZZ",
        isa_qualifier_receiver: str = "ZZ",
        interchange_control: int = 1,
        group_control: int = 1,
        transaction_control: int = 1,
        element_sep: str = "*",
        component_sep: str = ":",
        segment_term: str = "~",
        version: str = "00401",
    ):
        self.sender_id           = sender_id.ljust(15)[:15]
        self.receiver_id         = receiver_id.ljust(15)[:15]
        self.transaction_set_id  = transaction_set_id
        self.functional_id       = functional_id or self.FUNCTIONAL_ID_MAP.get(transaction_set_id, "XX")
        self.isa_qual_sender     = isa_qualifier_sender.ljust(2)[:2]
        self.isa_qual_receiver   = isa_qualifier_receiver.ljust(2)[:2]
        self.interchange_control = str(interchange_control).zfill(9)
        self.group_control       = str(group_control)
        self.transaction_control = str(transaction_control).zfill(4)
        self.element_sep         = element_sep
        self.component_sep       = component_sep
        self.segment_term        = segment_term
        self.version             = version

    def wrap(self, transaction_body: str) -> str:
        """
        Wrap transaction body with ISA/GS/ST/SE/GE/IEA envelopes.

        transaction_body: raw segment string between ST and SE (exclusive),
                          segments separated by segment_term.
        """
        now = datetime.now()
        date6  = now.strftime("%y%m%d")   # YYMMDD for ISA
        date8  = now.strftime("%Y%m%d")   # CCYYMMDD for GS
        time4  = now.strftime("%H%M")

        sep  = self.element_sep
        term = self.segment_term

        # Count segments in body for SE
        body_segments = [s.strip() for s in transaction_body.split(term) if s.strip()]
        segment_count = len(body_segments) + 2  # +2 for ST and SE

        isa = (
            f"ISA{sep}"
            f"00{sep}          {sep}"   # Auth info qualifier + info
            f"00{sep}          {sep}"   # Security info qualifier + info
            f"{self.isa_qual_sender}{sep}{self.sender_id}{sep}"
            f"{self.isa_qual_receiver}{sep}{self.receiver_id}{sep}"
            f"{date6}{sep}{time4}{sep}"
            f"^{sep}"                   # Repetition separator
            f"{self.version}{sep}"
            f"{self.interchange_control}{sep}"
            f"0{sep}"                   # Acknowledgement requested: 0=no
            f"P{sep}"                   # Usage indicator: P=production T=test
            f"{self.component_sep}"
            f"{term}"
        )

        gs = (
            f"GS{sep}"
            f"{self.functional_id}{sep}"
            f"{self.sender_id.strip()}{sep}"
            f"{self.receiver_id.strip()}{sep}"
            f"{date8}{sep}"
            f"{time4}{sep}"
            f"{self.group_control}{sep}"
            f"X{sep}"
            f"{self.version}"
            f"{term}"
        )

        st = f"ST{sep}{self.transaction_set_id}{sep}{self.transaction_control}{term}"
        se = f"SE{sep}{segment_count}{sep}{self.transaction_control}{term}"

        ge  = f"GE{sep}1{sep}{self.group_control}{term}"
        iea = f"IEA{sep}1{sep}{self.interchange_control}{term}"

        body_str = term.join(body_segments) + term

        return isa + gs + st + body_str + se + ge + iea

    def to_file(self, transaction_body: str, filepath: str):
        """Write the wrapped EDI to a file."""
        content = self.wrap(transaction_body)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"EDI written to: {filepath}")
