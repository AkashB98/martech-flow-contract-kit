"""Deterministic synthetic source records — fictional company only.

Lumen Trail Co. is invented for this kit. No real people, no real emails:
identifiers are opaque hashes-by-construction ("eh-0001"), amounts are a
fixed formula, and there is no randomness, network, or file input.

Batch shape (pinned by the golden evals):
- 100 records, ids rec-0000 .. rec-0099
- pipeline_amount = 100 + (i % 5) * 50  ->  100/150/200/250/300 repeating,
  batch total exactly $20,000
- consent is True for every record (a batch of opted-in web leads)
- campaign cycles search / social / email / partner / organic
"""
import hashlib

CAMPAIGNS = ("search", "social", "email", "partner", "organic")
N_RECORDS = 100


def _hash(prefix, i):
    digest = hashlib.sha256(f"{prefix}-{i}".encode()).hexdigest()[:12]
    return f"{prefix}-{digest}"


def pipeline_amount(i):
    return 100 + (i % 5) * 50


def build_source_records(n=N_RECORDS):
    records = []
    for i in range(n):
        records.append({
            "record_id": f"rec-{i:04d}",
            "email_hash": _hash("eh", i),
            "phone_hash": _hash("ph", i),
            "consent": True,
            "campaign": CAMPAIGNS[i % len(CAMPAIGNS)],
            "pipeline_amount": pipeline_amount(i),
        })
    return records


def true_pipeline(records):
    """Attributed pipeline if every consented record arrives intact."""
    return sum(r["pipeline_amount"] for r in records if r["consent"])
