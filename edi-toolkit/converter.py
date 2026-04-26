"""
utils/converter.py
------------------
Convert parsed X12 or EDIFACT objects to Python dicts / JSON.

Useful for feeding EDI data into databases, APIs, or data pipelines.

Author: Newton Boccia
GitHub: https://github.com/NewtonBoccia/edi-toolkit
"""

from __future__ import annotations
import json
from x12.parser import X12Interchange, X12Transaction
from edifact.parser import EdifactInterchange, EdifactMessage


class X12ToDict:
    """Convert X12 interchange to a normalized Python dict."""

    def convert(self, interchange: X12Interchange) -> dict:
        return {
            "type":           "X12",
            "sender":         interchange.sender_id,
            "receiver":       interchange.receiver_id,
            "date":           interchange.date,
            "time":           interchange.time,
            "control_number": interchange.control_number,
            "groups": [
                {
                    "functional_id":  g.functional_id,
                    "sender":         g.sender,
                    "receiver":       g.receiver,
                    "control_number": g.control_number,
                    "transactions": [
                        self._tx_to_dict(tx) for tx in g.transactions
                    ],
                }
                for g in interchange.groups
            ],
        }

    def _tx_to_dict(self, tx: X12Transaction) -> dict:
        return {
            "transaction_set":  tx.transaction_set_id,
            "control_number":   tx.control_number,
            "segments": [
                {
                    "id":       seg.id,
                    "elements": seg.elements,
                }
                for seg in tx.segments
            ],
        }

    def to_json(self, interchange: X12Interchange, indent: int = 2) -> str:
        return json.dumps(self.convert(interchange), indent=indent)


class EdifactToDict:
    """Convert EDIFACT interchange to a normalized Python dict."""

    def convert(self, interchange: EdifactInterchange) -> dict:
        return {
            "type":              "EDIFACT",
            "sender":            interchange.sender,
            "receiver":          interchange.receiver,
            "date":              interchange.date,
            "time":              interchange.time,
            "control_reference": interchange.control_reference,
            "messages": [
                self._msg_to_dict(msg) for msg in interchange.messages
            ],
        }

    def _msg_to_dict(self, msg: EdifactMessage) -> dict:
        return {
            "message_type":      msg.message_type,
            "message_version":   msg.message_version,
            "control_reference": msg.control_reference,
            "segments": [
                {
                    "tag":      seg.tag,
                    "elements": seg.elements,
                }
                for seg in msg.segments
            ],
        }

    def to_json(self, interchange: EdifactInterchange, indent: int = 2) -> str:
        return json.dumps(self.convert(interchange), indent=indent)


# ------------------------------------------------------------------
# Convenience: domain-specific extractors for common transaction types
# ------------------------------------------------------------------

def extract_850_purchase_order(tx: X12Transaction) -> dict:
    """
    Extract key fields from an X12 850 Purchase Order.
    Returns a clean dict ready for database insert or API call.
    """
    beg = tx.find_first("BEG")
    ctt = tx.find_first("CTT")
    line_items = []

    for po1 in tx.find("PO1"):
        pid = tx.find_first("PID")  # Product description (simplified)
        line_items.append({
            "line_number":   po1.element(1),
            "quantity":      po1.element(2),
            "unit":          po1.element(3),
            "unit_price":    po1.element(4),
            "basis":         po1.element(5),
            "product_id":    po1.element(7),
        })

    return {
        "transaction_type":    "850",
        "purpose_code":        beg.element(1) if beg else "",
        "po_type":             beg.element(2) if beg else "",
        "po_number":           beg.element(3) if beg else "",
        "po_date":             beg.element(5) if beg else "",
        "total_line_items":    ctt.element(1) if ctt else "",
        "line_items":          line_items,
    }


def extract_810_invoice(tx: X12Transaction) -> dict:
    """Extract key fields from an X12 810 Invoice."""
    big = tx.find_first("BIG")
    tds = tx.find_first("TDS")
    line_items = []

    for it1 in tx.find("IT1"):
        line_items.append({
            "line_number":  it1.element(1),
            "quantity":     it1.element(2),
            "unit":         it1.element(3),
            "unit_price":   it1.element(4),
            "basis":        it1.element(5),
            "product_id":   it1.element(7),
        })

    return {
        "transaction_type": "810",
        "invoice_date":     big.element(1) if big else "",
        "invoice_number":   big.element(2) if big else "",
        "po_number":        big.element(4) if big else "",
        "total_amount":     tds.element(1) if tds else "",
        "line_items":       line_items,
    }
