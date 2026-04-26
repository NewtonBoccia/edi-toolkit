"""
x12/validator.py
----------------
Validates X12 transactions for required segments and element presence.

Supports 850 (PO), 810 (Invoice), 856 (ASN) out of the box.
Extend REQUIRED_SEGMENTS to add more transaction types.

Author: Newton Boccia
GitHub: https://github.com/NewtonBoccia/edi-toolkit
"""

from __future__ import annotations
from dataclasses import dataclass, field
from x12.parser import X12Transaction, X12Interchange


# Required segments per transaction type
# Format: { "transaction_id": ["SEG1", "SEG2", ...] }
REQUIRED_SEGMENTS: dict[str, list[str]] = {
    "850": ["BEG", "N1", "PO1", "CTT"],   # Purchase Order
    "810": ["BIG", "N1", "IT1", "TDS"],   # Invoice
    "856": ["BSN", "HL",  "TD1", "CTT"],  # Ship Notice / ASN
    "214": ["B10", "L11", "AT7"],         # Transportation Carrier Shipment Status
    "997": ["AK1", "AK9"],               # Functional Acknowledgement
}


@dataclass
class ValidationResult:
    transaction_set_id: str
    control_number: str
    is_valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def __str__(self):
        status = "✔ VALID" if self.is_valid else "❌ INVALID"
        lines = [f"[{status}] TX {self.transaction_set_id} / Ctrl {self.control_number}"]
        for e in self.errors:
            lines.append(f"  ❌ {e}")
        for w in self.warnings:
            lines.append(f"  ⚠  {w}")
        return "\n".join(lines)


class X12Validator:
    """
    Validate X12 transactions against required segment rules.

    Usage:
        from x12.parser import X12Parser
        from x12.validator import X12Validator

        interchange = X12Parser().parse_file("sample_850.edi")
        validator = X12Validator()
        results = validator.validate_interchange(interchange)

        for r in results:
            print(r)
    """

    def validate_transaction(self, tx: X12Transaction) -> ValidationResult:
        errors: list[str] = []
        warnings: list[str] = []

        present_ids = {seg.id for seg in tx.segments}
        required = REQUIRED_SEGMENTS.get(tx.transaction_set_id, [])

        if not required:
            warnings.append(
                f"No validation rules defined for transaction type {tx.transaction_set_id}."
            )

        for seg_id in required:
            if seg_id not in present_ids:
                errors.append(f"Required segment {seg_id} is missing.")

        # Transaction-specific element checks
        if tx.transaction_set_id == "850":
            self._validate_850(tx, errors, warnings)
        elif tx.transaction_set_id == "810":
            self._validate_810(tx, errors, warnings)
        elif tx.transaction_set_id == "856":
            self._validate_856(tx, errors, warnings)

        return ValidationResult(
            transaction_set_id = tx.transaction_set_id,
            control_number     = tx.control_number,
            is_valid           = len(errors) == 0,
            errors             = errors,
            warnings           = warnings,
        )

    def validate_interchange(self, interchange: X12Interchange) -> list[ValidationResult]:
        results = []
        for group in interchange.groups:
            for tx in group.transactions:
                results.append(self.validate_transaction(tx))
        return results

    # ------------------------------------------------------------------
    # Transaction-specific validators
    # ------------------------------------------------------------------

    def _validate_850(self, tx: X12Transaction, errors: list, warnings: list):
        """Purchase Order specific checks."""
        beg = tx.find_first("BEG")
        if beg:
            if not beg.element(3):
                errors.append("BEG03 (Purchase Order Number) is empty.")
            if not beg.element(5):
                warnings.append("BEG05 (Purchase Order Date) is empty.")
        else:
            errors.append("BEG segment not found.")

        po1_list = tx.find("PO1")
        if not po1_list:
            errors.append("No PO1 (line item) segments found.")
        else:
            for i, po1 in enumerate(po1_list, start=1):
                if not po1.element(2):
                    warnings.append(f"PO1 line {i}: quantity (PO102) is empty.")
                if not po1.element(4):
                    warnings.append(f"PO1 line {i}: unit price (PO104) is empty.")

    def _validate_810(self, tx: X12Transaction, errors: list, warnings: list):
        """Invoice specific checks."""
        big = tx.find_first("BIG")
        if big:
            if not big.element(2):
                errors.append("BIG02 (Invoice Number) is empty.")
        else:
            errors.append("BIG segment not found.")

        tds = tx.find_first("TDS")
        if tds:
            if not tds.element(1):
                errors.append("TDS01 (Total Invoice Amount) is empty.")

    def _validate_856(self, tx: X12Transaction, errors: list, warnings: list):
        """ASN / Ship Notice specific checks."""
        bsn = tx.find_first("BSN")
        if bsn:
            if not bsn.element(2):
                errors.append("BSN02 (Shipment Identification Number) is empty.")
            if not bsn.element(3):
                errors.append("BSN03 (Shipment Date) is empty.")

        hl_list = tx.find("HL")
        if not hl_list:
            errors.append("No HL (Hierarchical Level) segments found — invalid ASN structure.")
