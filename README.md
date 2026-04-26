# 📦 edi-toolkit

> Lightweight Python toolkit for parsing, validating, and converting EDI files — X12 (ANSI) and EDIFACT.

No heavyweight dependencies. Pure Python 3.8+. Built for integration engineers who need to handle EDI data in pipelines, ETL flows, or SAP interfaces.

---

## 🚀 Features

- **X12 Parser** — Full ISA/GS/ST envelope parsing, any transaction type (850, 810, 856, 214, 997...)
- **EDIFACT Parser** — UNB/UNH envelope parsing with UNA delimiter detection (ORDERS, INVOIC, DESADV...)
- **Validator** — Required segment checks with transaction-specific element validation
- **Converter** — EDI → Python dict / JSON for use in APIs, databases, and data pipelines
- **Envelope Builder** — Programmatically generate valid X12 ISA/GS/ST wrappers for outbound EDI

---

## 📁 Structure

```
edi-toolkit/
├── x12/
│   ├── parser.py        # X12 parser → X12Interchange object
│   └── validator.py     # Segment + element validation (850, 810, 856...)
├── edifact/
│   ├── parser.py        # EDIFACT parser → EdifactInterchange object
│   └── validator.py     # EDIFACT message validation
├── utils/
│   ├── converter.py     # EDI → dict/JSON + domain extractors (850, 810)
│   └── envelope.py      # X12 ISA/GS/ST envelope builder
└── examples/
    ├── sample_850.edi   # Purchase Order X12 sample
    └── sample_810.edi   # Invoice X12 sample
```

---

## ⚡ Quick Start

### Parse an X12 file

```python
from x12.parser import X12Parser

parser = X12Parser()
interchange = parser.parse_file("examples/sample_850.edi")

for group in interchange.groups:
    for tx in group.transactions:
        beg = tx.find_first("BEG")
        print(f"PO Number : {beg.element(3)}")
        print(f"PO Date   : {beg.element(5)}")

        for po1 in tx.find("PO1"):
            print(f"  Line {po1.element(1)}: qty={po1.element(2)} price={po1.element(4)}")
```

### Validate an X12 transaction

```python
from x12.parser import X12Parser
from x12.validator import X12Validator

interchange = X12Parser().parse_file("examples/sample_850.edi")
validator = X12Validator()
results = validator.validate_interchange(interchange)

for r in results:
    print(r)
# [✔ VALID] TX 850 / Ctrl 0001
```

### Convert EDI to JSON

```python
from x12.parser import X12Parser
from utils.converter import X12ToDict

interchange = X12Parser().parse_file("examples/sample_810.edi")
print(X12ToDict().to_json(interchange))
```

### Extract structured data from 850

```python
from x12.parser import X12Parser
from utils.converter import extract_850_purchase_order

interchange = X12Parser().parse_file("examples/sample_850.edi")
tx = interchange.groups[0].transactions[0]
po = extract_850_purchase_order(tx)
print(po["po_number"])    # PO-2026-0042
print(po["line_items"])   # list of dicts
```

### Parse EDIFACT

```python
from edifact.parser import EdifactParser

interchange = EdifactParser().parse_file("my_orders.edi")
for msg in interchange.messages:
    print(f"Type: {msg.message_type}")
    bgm = msg.find_first("BGM")
    print(f"Document: {bgm.element(2)}")
```

### Generate outbound X12

```python
from utils.envelope import X12EnvelopeBuilder

builder = X12EnvelopeBuilder(
    sender_id="MYCOMPANY",
    receiver_id="PARTNER",
    transaction_set_id="850",
)

body = (
    "BEG*00*SA*PO-001**20260101~"
    "N1*BY*BUYER CORP*92*12345~"
    "PO1*1*10*EA*99.50**IN*ABC-001~"
    "CTT*1~"
)

edi_string = builder.wrap(body)
print(edi_string)
```

---

## 🧩 Supported Transaction Types

| X12 | Description | Validated |
|-----|-------------|-----------|
| 850 | Purchase Order | ✅ |
| 810 | Invoice | ✅ |
| 856 | Ship Notice (ASN) | ✅ |
| 214 | Transportation Status | ✅ |
| 997 | Functional Acknowledgement | ✅ |

| EDIFACT | Description |
|---------|-------------|
| ORDERS  | Purchase Order |
| INVOIC  | Invoice |
| DESADV  | Despatch Advice (ASN) |
| ORDRSP  | Order Response |

---

## ⚙️ Requirements

- Python 3.8+
- No external dependencies (standard library only)

---

## 👤 Author

**Newton Boccia** · SAP Integration & EDI Specialist  
[LinkedIn](https://www.linkedin.com/in/francis-newton-boccia) · [GitHub](https://github.com/NewtonBoccia)
