"""Reproducible synthetic dataset generator for UPI recurring-mandate anomaly detection.

Generation logic is strictly separated from JSONL export so callers can either
consume in-memory records or write reproducible datasets to disk.

Every generated record contains:
- ``event``: A dictionary matching ``backend.app.schemas.analyze.MandateEventInput``
  (with ``extra="forbid"`` compatibility and embedded historical context in
  ``baseline_amount`` and ``recent_debits``).
- Top-level ground-truth metadata (``record_id``, ``label``, ``expected_tier``,
  ``scenario_category``, ``scenario_id``, ``restraint_expected``, ``split``,
  ``notes``) kept outside ``event`` so backend schema validation never rejects them.
"""

from __future__ import annotations

import argparse
import json
import random
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Literal

Label = Literal["benign", "suspicious"]
ExpectedTier = Literal["normal", "review", "high_priority_review"]
SplitName = Literal["train", "test"]

SCENARIO_CATEGORIES: tuple[str, ...] = (
    "normal_recurring",
    "unexpected_amount_jump",
    "cadence_frequency_shift",
    "linked_incident_ring",
    "benign_restraint",
    "incomplete_baseline",
    "retry_burst_anomaly",
)

CADENCE_DAYS: dict[str, int] = {
    "weekly": 7,
    "monthly": 30,
    "quarterly": 90,
}

DEFAULT_OUTPUT_PATH = Path(__file__).resolve().parent / "datasets" / "synthetic_mandates_v1.jsonl"

_SYNTHETIC_MERCHANTS: dict[str, list[tuple[str, str, str, str]]] = {
    "normal": [
        ("MRC-SYN-STRM", "StreamBox Synthetic", "streambox@syntheticupi", "OTT Subscription"),
        ("MRC-SYN-MUSC", "NoteWave Audio", "notewave@syntheticupi", "Music Streaming"),
        ("MRC-SYN-NEWS", "DailyBrief Digital", "dailybrief@syntheticupi", "News Media"),
        ("MRC-SYN-UTIL", "MetroNet Fiber", "metronet@syntheticupi", "Broadband Utility"),
    ],
    "suspicious": [
        ("MRC-SYN-FITN", "QuickFit Trial Lab", "quickfitlab@syntheticupi", "Fitness App"),
        ("MRC-SYN-CLOD", "CloudVault Mirror", "cloudvault@syntheticupi", "Cloud Storage"),
        ("MRC-SYN-REWD", "EasyRewards Hub", "easyrewards@syntheticupi", "Rewards Club"),
        ("MRC-SYN-PDFX", "DocuScan Pro Plus", "docuscan@syntheticupi", "Productivity"),
    ],
    "benign_restraint": [
        ("MRC-SYN-EDUL", "EduLearn Annual", "edulearn@syntheticupi", "Education"),
        ("MRC-SYN-HLTH", "CarePlus Pharmacy", "careplus@syntheticupi", "Healthcare"),
        ("MRC-SYN-TRNS", "CityPass Transit", "citypass@syntheticupi", "Transit"),
    ],
}

_RING_PAYEES: tuple[str, ...] = (
    "collect-ring-01@syntheticupi",
    "collect-ring-02@syntheticupi",
    "collect-ring-03@syntheticupi",
)

_RING_URLS: tuple[str, ...] = (
    "https://renew-fast.example/mandate",
    "https://verify-autopay.example/claim",
    "https://billing-sync.example/confirm",
)


@dataclass(frozen=True)
class SyntheticMandateRecord:
    """Single labelled synthetic mandate debit record with ground-truth metadata."""

    record_id: str
    scenario_id: str
    scenario_category: str
    label: Label
    expected_tier: ExpectedTier
    restraint_expected: bool
    split: SplitName
    notes: str
    event: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _iso_utc(dt: datetime) -> str:
    return dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _make_utr(rng: random.Random, dt: datetime, seq: int) -> str:
    suffix = rng.randint(1000, 9999)
    return f"UTR{dt.strftime('%Y%m%d')}SYN{seq:04d}{suffix}"


def _build_recent_debits(
    rng: random.Random,
    *,
    anchor_dt: datetime,
    cadence: str,
    baseline_amount: float,
    count: int,
    seq_base: int,
    jitter_pct: float = 0.0,
    burst_same_day: bool = False,
) -> list[dict[str, Any]]:
    step_days = CADENCE_DAYS.get(cadence, 30)
    history: list[dict[str, Any]] = []
    for i in range(count, 0, -1):
        if burst_same_day and i <= 2:
            dt = anchor_dt - timedelta(hours=rng.randint(1, 10) * i)
        else:
            dt = anchor_dt - timedelta(days=step_days * i)
        factor = 1.0 + rng.uniform(-jitter_pct, jitter_pct)
        amt = round(max(10.0, baseline_amount * factor), 2)
        history.append(
            {
                "debit_timestamp": _iso_utc(dt),
                "debit_amount": amt,
                "status": "settled",
                "utr_number": _make_utr(rng, dt, seq_base + i),
            }
        )
    return history


def _pick_merchant(rng: random.Random, bucket: str) -> tuple[str, str, str, str]:
    return rng.choice(_SYNTHETIC_MERCHANTS[bucket])


def _base_event(
    *,
    mandate_id: str,
    merchant_id: str,
    merchant_name: str,
    merchant_vpa: str | None,
    merchant_category: str | None,
    scenario_tag: str,
    debit_amount: float,
    baseline_amount: float | None,
    cadence: str,
    debits_last_24h: int,
    retry_count: int,
    payee_metadata_changed: bool,
    merchant_verified_benign: bool,
    prior_user_notice: bool,
    utr_number: str | None,
    debit_timestamp: str,
    recent_debits: list[dict[str, Any]],
    shared_payees: list[str] | None = None,
    linked_urls: list[str] | None = None,
    related_mandates: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "mandate_id": mandate_id,
        "merchant_id": merchant_id,
        "merchant_name": merchant_name,
        "merchant_vpa": merchant_vpa,
        "merchant_category": merchant_category,
        "scenario_tag": scenario_tag,
        "debit_amount": round(float(debit_amount), 2),
        "baseline_amount": round(float(baseline_amount), 2)
        if baseline_amount is not None
        else None,
        "cadence": cadence,
        "debits_last_24h": int(debits_last_24h),
        "retry_count": int(retry_count),
        "payee_metadata_changed": bool(payee_metadata_changed),
        "merchant_verified_benign": bool(merchant_verified_benign),
        "prior_user_notice": bool(prior_user_notice),
        "utr_number": utr_number,
        "debit_timestamp": debit_timestamp,
        "recent_debits": recent_debits,
        "shared_payees": shared_payees or [],
        "linked_urls": linked_urls or [],
        "related_mandates": related_mandates or [],
    }


def _generate_category_record(
    rng: random.Random,
    *,
    category: str,
    index: int,
    split: SplitName,
) -> SyntheticMandateRecord:
    base_time = datetime(2027, 1, 1, 9, 0, tzinfo=UTC) + timedelta(
        days=rng.randint(0, 25),
        hours=rng.randint(0, 12),
        minutes=rng.randint(0, 59),
    )
    mandate_id = f"MND-SYN-{index:04d}"
    cadence = rng.choice(("weekly", "monthly", "quarterly"))
    baseline = float(rng.choice((149, 199, 249, 299, 499, 799)))
    utr = _make_utr(rng, base_time, index)

    if category == "normal_recurring":
        mid, mname, mvpa, mcat = _pick_merchant(rng, "normal")
        jitter = rng.uniform(-0.02, 0.02)
        debit = round(baseline * (1.0 + jitter), 2)
        history = _build_recent_debits(
            rng,
            anchor_dt=base_time,
            cadence=cadence,
            baseline_amount=baseline,
            count=rng.randint(3, 5),
            seq_base=index * 10,
            jitter_pct=0.01,
        )
        return SyntheticMandateRecord(
            record_id=f"SYN-{index:04d}",
            scenario_id="A_normal",
            scenario_category=category,
            label="benign",
            expected_tier="normal",
            restraint_expected=False,
            split=split,
            notes="Steady recurring debit matching historical baseline and cadence.",
            event=_base_event(
                mandate_id=mandate_id,
                merchant_id=mid,
                merchant_name=mname,
                merchant_vpa=mvpa,
                merchant_category=mcat,
                scenario_tag="A_normal",
                debit_amount=debit,
                baseline_amount=baseline,
                cadence=cadence,
                debits_last_24h=1,
                retry_count=0,
                payee_metadata_changed=False,
                merchant_verified_benign=False,
                prior_user_notice=False,
                utr_number=utr,
                debit_timestamp=_iso_utc(base_time),
                recent_debits=history,
            ),
        )

    if category == "unexpected_amount_jump":
        mid, mname, mvpa, mcat = _pick_merchant(rng, "suspicious")
        multiplier = rng.uniform(2.6, 4.8)
        debit = round(baseline * multiplier, 2)
        meta_changed = rng.random() < 0.7
        history = _build_recent_debits(
            rng,
            anchor_dt=base_time,
            cadence=cadence,
            baseline_amount=baseline,
            count=rng.randint(3, 5),
            seq_base=index * 10,
        )
        return SyntheticMandateRecord(
            record_id=f"SYN-{index:04d}",
            scenario_id="B_amount_change",
            scenario_category=category,
            label="suspicious",
            expected_tier="high_priority_review",
            restraint_expected=False,
            split=split,
            notes="Unannounced amount spike significantly above historical mandate baseline.",
            event=_base_event(
                mandate_id=mandate_id,
                merchant_id=mid,
                merchant_name=mname,
                merchant_vpa=mvpa,
                merchant_category=mcat,
                scenario_tag="B_amount_change",
                debit_amount=debit,
                baseline_amount=baseline,
                cadence=cadence,
                debits_last_24h=1,
                retry_count=0,
                payee_metadata_changed=meta_changed,
                merchant_verified_benign=False,
                prior_user_notice=False,
                utr_number=utr,
                debit_timestamp=_iso_utc(base_time),
                recent_debits=history,
            ),
        )

    if category == "cadence_frequency_shift":
        mid, mname, mvpa, mcat = _pick_merchant(rng, "suspicious")
        cadence = rng.choice(("monthly", "quarterly"))
        debits_24h = rng.randint(3, 6)
        retries = rng.randint(1, 3)
        history = _build_recent_debits(
            rng,
            anchor_dt=base_time,
            cadence=cadence,
            baseline_amount=baseline,
            count=rng.randint(3, 5),
            seq_base=index * 10,
            burst_same_day=True,
        )
        return SyntheticMandateRecord(
            record_id=f"SYN-{index:04d}",
            scenario_id="C_frequency_shift",
            scenario_category=category,
            label="suspicious",
            expected_tier="review",
            restraint_expected=False,
            split=split,
            notes="Multiple debits in 24h violating established monthly/quarterly cadence.",
            event=_base_event(
                mandate_id=mandate_id,
                merchant_id=mid,
                merchant_name=mname,
                merchant_vpa=mvpa,
                merchant_category=mcat,
                scenario_tag="C_frequency_shift",
                debit_amount=baseline,
                baseline_amount=baseline,
                cadence=cadence,
                debits_last_24h=debits_24h,
                retry_count=retries,
                payee_metadata_changed=False,
                merchant_verified_benign=False,
                prior_user_notice=False,
                utr_number=utr,
                debit_timestamp=_iso_utc(base_time),
                recent_debits=history,
            ),
        )

    if category == "linked_incident_ring":
        mid, mname, mvpa, mcat = _pick_merchant(rng, "suspicious")
        payee = rng.choice(_RING_PAYEES)
        url = rng.choice(_RING_URLS)
        related = [f"MND-SYN-RING-{rng.randint(10, 99)}", f"MND-SYN-RING-{rng.randint(10, 99)}"]
        debit = round(baseline * rng.uniform(2.0, 4.0), 2)
        history = _build_recent_debits(
            rng,
            anchor_dt=base_time,
            cadence=cadence,
            baseline_amount=baseline,
            count=rng.randint(2, 4),
            seq_base=index * 10,
        )
        return SyntheticMandateRecord(
            record_id=f"SYN-{index:04d}",
            scenario_id="D_linked_incident",
            scenario_category=category,
            label="suspicious",
            expected_tier="high_priority_review",
            restraint_expected=False,
            split=split,
            notes="Shares downstream payee/URL identifiers with other flagged synthetic mandates.",
            event=_base_event(
                mandate_id=mandate_id,
                merchant_id=mid,
                merchant_name=mname,
                merchant_vpa=mvpa,
                merchant_category=mcat,
                scenario_tag="D_linked_incident",
                debit_amount=debit,
                baseline_amount=baseline,
                cadence=cadence,
                debits_last_24h=rng.randint(1, 2),
                retry_count=rng.randint(0, 2),
                payee_metadata_changed=rng.random() < 0.5,
                merchant_verified_benign=False,
                prior_user_notice=False,
                utr_number=utr,
                debit_timestamp=_iso_utc(base_time),
                recent_debits=history,
                shared_payees=[payee],
                linked_urls=[url],
                related_mandates=related,
            ),
        )

    if category == "benign_restraint":
        mid, mname, mvpa, mcat = _pick_merchant(rng, "benign_restraint")
        debit = round(baseline * rng.uniform(1.8, 3.0), 2)
        verified_benign = True
        prior_notice = rng.random() < 0.85
        history = _build_recent_debits(
            rng,
            anchor_dt=base_time,
            cadence=cadence,
            baseline_amount=baseline,
            count=rng.randint(3, 5),
            seq_base=index * 10,
        )
        return SyntheticMandateRecord(
            record_id=f"SYN-{index:04d}",
            scenario_id="E_false_positive",
            scenario_category=category,
            label="benign",
            expected_tier="review",
            restraint_expected=True,
            split=split,
            notes=(
                "Legitimate plan upgrade or annual renewal with verified benign merchant "
                "and/or prior user notice; requires restraint rather than aggressive escalation."
            ),
            event=_base_event(
                mandate_id=mandate_id,
                merchant_id=mid,
                merchant_name=mname,
                merchant_vpa=mvpa,
                merchant_category=mcat,
                scenario_tag="E_false_positive",
                debit_amount=debit,
                baseline_amount=baseline,
                cadence=cadence,
                debits_last_24h=1,
                retry_count=0,
                payee_metadata_changed=False,
                merchant_verified_benign=verified_benign,
                prior_user_notice=prior_notice,
                utr_number=utr,
                debit_timestamp=_iso_utc(base_time),
                recent_debits=history,
            ),
        )

    if category == "incomplete_baseline":
        is_suspicious = rng.random() < 0.5
        bucket = "suspicious" if is_suspicious else "normal"
        mid, mname, mvpa, mcat = _pick_merchant(rng, bucket)
        missing_utr = rng.random() < 0.6
        missing_vpa = rng.random() < 0.5
        debit = round(baseline * (rng.uniform(1.8, 3.2) if is_suspicious else 1.0), 2)
        return SyntheticMandateRecord(
            record_id=f"SYN-{index:04d}",
            scenario_id="F_incomplete_baseline",
            scenario_category=category,
            label="suspicious" if is_suspicious else "benign",
            expected_tier="review",
            restraint_expected=not is_suspicious,
            split=split,
            notes="Incomplete baseline/history fields; detector should lower confidence and surface uncertainty.",
            event=_base_event(
                mandate_id=mandate_id,
                merchant_id=mid,
                merchant_name=mname,
                merchant_vpa=None if missing_vpa else mvpa,
                merchant_category=mcat,
                scenario_tag="F_incomplete_baseline",
                debit_amount=debit,
                baseline_amount=None,
                cadence=cadence,
                debits_last_24h=2 if is_suspicious else 1,
                retry_count=2 if is_suspicious else 0,
                payee_metadata_changed=is_suspicious and (rng.random() < 0.5),
                merchant_verified_benign=not is_suspicious,
                prior_user_notice=not is_suspicious,
                utr_number=None if missing_utr else utr,
                debit_timestamp=_iso_utc(base_time),
                recent_debits=[],
            ),
        )

    if category == "retry_burst_anomaly":
        mid, mname, mvpa, mcat = _pick_merchant(rng, "suspicious")
        odd_hour_dt = base_time.replace(hour=rng.randint(1, 4), minute=rng.randint(0, 59))
        retries = rng.randint(3, 8)
        debits_24h = rng.randint(3, 6)
        history = _build_recent_debits(
            rng,
            anchor_dt=odd_hour_dt,
            cadence=cadence,
            baseline_amount=baseline,
            count=rng.randint(3, 5),
            seq_base=index * 10,
            burst_same_day=True,
        )
        return SyntheticMandateRecord(
            record_id=f"SYN-{index:04d}",
            scenario_id="G_retry_burst",
            scenario_category=category,
            label="suspicious",
            expected_tier="high_priority_review" if retries >= 5 else "review",
            restraint_expected=False,
            split=split,
            notes="Repeated automated debit retry burst during off-peak hours.",
            event=_base_event(
                mandate_id=mandate_id,
                merchant_id=mid,
                merchant_name=mname,
                merchant_vpa=mvpa,
                merchant_category=mcat,
                scenario_tag="G_retry_burst",
                debit_amount=round(baseline * rng.uniform(1.0, 1.8), 2),
                baseline_amount=baseline,
                cadence=cadence,
                debits_last_24h=debits_24h,
                retry_count=retries,
                payee_metadata_changed=rng.random() < 0.4,
                merchant_verified_benign=False,
                prior_user_notice=False,
                utr_number=utr,
                debit_timestamp=_iso_utc(odd_hour_dt),
                recent_debits=history,
            ),
        )

    raise ValueError(f"Unsupported scenario category: {category}")


def generate_synthetic_dataset(
    *,
    seed: int = 42,
    samples_per_category: int = 30,
    test_ratio: float = 0.25,
) -> list[SyntheticMandateRecord]:
    """Generate a deterministic, balanced synthetic mandate event dataset."""
    if samples_per_category <= 0:
        raise ValueError("samples_per_category must be positive")
    if not 0.0 <= test_ratio < 1.0:
        raise ValueError("test_ratio must be in [0.0, 1.0)")

    rng = random.Random(seed)
    records: list[SyntheticMandateRecord] = []
    seq = 1
    test_cutoff = max(1, int(round(samples_per_category * test_ratio))) if test_ratio > 0 else 0

    for category in SCENARIO_CATEGORIES:
        splits: list[SplitName] = [
            "test" if idx < test_cutoff else "train"
            for idx in range(samples_per_category)
        ]
        rng.shuffle(splits)
        for split in splits:
            records.append(
                _generate_category_record(
                    rng,
                    category=category,
                    index=seq,
                    split=split,
                )
            )
            seq += 1

    return records


def export_dataset_jsonl(
    records: list[SyntheticMandateRecord],
    output_path: Path = DEFAULT_OUTPUT_PATH,
) -> Path:
    """Write generated records to a UTF-8 JSONL file."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as fh:
        for rec in records:
            fh.write(json.dumps(rec.to_dict(), sort_keys=True) + "\n")
    return output_path


def load_dataset_jsonl(input_path: Path = DEFAULT_OUTPUT_PATH) -> list[dict[str, Any]]:
    """Read synthetic records back from a JSONL file."""
    records: list[dict[str, Any]] = []
    with Path(input_path).open("r", encoding="utf-8") as fh:
        for line in fh:
            stripped = line.strip()
            if stripped:
                records.append(json.loads(stripped))
    return records


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate FlashShield synthetic mandate dataset.")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic RNG seed (default: 42).")
    parser.add_argument(
        "--samples-per-category",
        type=int,
        default=30,
        help="Number of records per scenario category (default: 30).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help=f"Output JSONL path (default: {DEFAULT_OUTPUT_PATH}).",
    )
    args = parser.parse_args(argv)

    records = generate_synthetic_dataset(
        seed=args.seed,
        samples_per_category=args.samples_per_category,
    )
    written_path = export_dataset_jsonl(records, args.output)
    print(f"Generated {len(records)} records (seed={args.seed}) -> {written_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
