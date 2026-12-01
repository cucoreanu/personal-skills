#!/usr/bin/env python3
"""Parse MAIB 'Extras de cont' PDFs into reconciled JSON.

Usage:
  python parse_maib.py --label "Visa Gold" statement.pdf [--label "Main" other.pdf ...]

Prints one JSON object to stdout. Exits 1 when a statement's own summary
does not match the parsed lines. Does not print passwords or write files.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

DATE = re.compile(r"^(\d{4}-\d{2}-\d{2})(?:\s+(\d{4}-\d{2}-\d{2}))?(?:\s+(.*))?$")
MONEY = r"-?\d{1,3}(?:\s\d{3})*\.\d{2}"
AMOUNT = re.compile(rf"({MONEY})\s+MDL\s+({MONEY})(?:\s+({MONEY}))?\s*$")
PAGE_MARK = re.compile(r"^\d+\s+\d+din$")
MASK = re.compile(r"\d{6}\*+\d{3,4}")
ACCOUNT_NO = re.compile(r"\b(\d{8,})\b")


def money(value: str) -> float:
    return round(float(value.replace(" ", "")), 2)


def extract_text(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError:
        sys.stderr.write(
            "pypdf is not installed. Create a temporary venv:\n"
            "  uv venv /tmp/maib-venv && uv pip install --python /tmp/maib-venv/bin/python pypdf\n"
            "  /tmp/maib-venv/bin/python parse_maib.py ...\n"
        )
        raise SystemExit(2)
    reader = PdfReader(str(path))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def field(text: str, label: str) -> str | None:
    match = re.search(rf"{label}:\s*(.+)", text)
    return match.group(1).strip() if match else None


def summary_amount(text: str, label: str) -> float | None:
    raw = field(text, label)
    if raw is None:
        return None
    token = raw.split()[0] if " " in raw and not re.fullmatch(rf"{MONEY}", raw) else raw
    # labels are followed by the amount alone on the extracted line
    match = re.search(rf"({MONEY})", raw)
    return money(match.group(1)) if match else None


def section_of(line: str) -> str | None:
    lowered = line.lower()
    if "#cont" in lowered:
        return "account"
    if "procesare" in lowered:
        return "pending"
    if "#cardul" in lowered:
        return "card"
    return None


def classify(description: str, pending: bool) -> str:
    if pending:
        return "pending"
    lowered = description.lower()
    if "comision" in lowered:
        return "fee"
    if re.search(r"\batm\b", lowered):
        return "cash"
    if "a2a" in lowered:
        return "a2a"
    if "p2p" in lowered:
        return "p2p"
    if "mia" in lowered:
        return "mia"
    if "salariu" in lowered or "cashback" in lowered:
        return "income"
    if "iban" in lowered:
        return "transfer"
    return "merchant"


def parse_statement(path: Path, label: str) -> dict:
    text = extract_text(path)
    period = re.search(
        r"(\d{2})\.(\d{2})\.(\d{4})\s*-\s*(\d{2})\.(\d{2})\.(\d{4})", text
    )
    start = end = None
    if period:
        start = f"{period.group(3)}-{period.group(2)}-{period.group(1)}"
        end = f"{period.group(6)}-{period.group(5)}-{period.group(4)}"

    summary = {
        "opening": summary_amount(text, "Sold inițial"),
        "out": summary_amount(text, "Total ieșiri"),
        "in": summary_amount(text, "Total intrări"),
        "fee": summary_amount(text, "Total comision"),
        "closing": summary_amount(text, "Sold final"),
        "available": summary_amount(text, "Sold Disponibil"),
        "pending": summary_amount(text, "Total în procesare"),
    }

    section = "account"
    card = None
    pending_tx = False
    transactions: list[dict] = []
    cards: list[str] = []
    current: dict | None = None

    def finish(amount_line: str, prefix: str) -> None:
        nonlocal current
        if current is None:
            return
        found = AMOUNT.search(amount_line)
        if not found:
            current["description"] = clean(" ".join(
                part for part in (current["description"], prefix, amount_line) if part
            ))
            return
        signed = money(found.group(1))
        posted = money(found.group(2))
        if abs(abs(signed) - posted) > 0.01:
            current["amount_mismatch"] = {"signed": signed, "posted": posted}
        before = amount_line[: found.start()].strip()
        description = clean(" ".join(
            part for part in (current["description"], prefix, before) if part
        ))
        transactions.append(
            {
                "date": current["date"],
                "posted": current["posted"],
                "description": description,
                "amount": signed,
                "section": current["section"],
                "card": current["card"],
                "pending": current["pending"],
                "kind": classify(description, current["pending"]),
            }
        )
        current = None

    for raw in text.splitlines():
        line = raw.strip()
        if not line or PAGE_MARK.match(line) or line.startswith("Sfârșitul"):
            continue
        kind = section_of(line)
        if kind and current is None:
            section = kind
            pending_tx = kind == "pending"
            found_cards = MASK.findall(line)
            if found_cards:
                card = found_cards[-1]
                if card not in cards:
                    cards.append(card)
            continue
        if current and AMOUNT.search(line):
            finish(line, "")
            continue
        started = DATE.match(line)
        if started and current is None:
            rest = started.group(3) or ""
            current = {
                "date": started.group(1),
                "posted": started.group(2),
                "description": "",
                "section": "pending" if pending_tx else section,
                "card": card,
                "pending": pending_tx,
            }
            if AMOUNT.search(rest):
                finish(rest, "")
            elif rest:
                current["description"] = rest
            continue
        if current is not None:
            current["description"] = clean(f"{current['description']} {line}")

    if current is not None:
        transactions.append(
            {
                **{k: current[k] for k in ("date", "posted", "section", "card", "pending")},
                "description": current["description"],
                "amount": None,
                "kind": "unparsed",
            }
        )

    posted = [tx for tx in transactions if not tx["pending"] and tx["amount"] is not None]
    pending_rows = [tx for tx in transactions if tx["pending"] and tx["amount"] is not None]
    out_sum = round(sum(-tx["amount"] for tx in posted if tx["amount"] < 0), 2)
    in_sum = round(sum(tx["amount"] for tx in posted if tx["amount"] > 0), 2)
    pending_sum = round(sum(-tx["amount"] for tx in pending_rows if tx["amount"] < 0), 2)
    opening = summary["opening"] or 0.0
    net = round(sum(tx["amount"] for tx in posted), 2)
    problems = []
    if summary["out"] is not None and abs(out_sum - summary["out"]) > 0.01:
        problems.append(f"outflows {out_sum} != Total ieșiri {summary['out']}")
    if summary["in"] is not None and abs(in_sum - summary["in"]) > 0.01:
        problems.append(f"inflows {in_sum} != Total intrări {summary['in']}")
    if summary["closing"] is not None and abs(opening + net - summary["closing"]) > 0.01:
        problems.append(
            f"opening + posted {round(opening + net, 2)} != Sold final {summary['closing']}"
        )
    if summary["pending"] is not None and abs(pending_sum - summary["pending"]) > 0.01:
        problems.append(f"pending {pending_sum} != Total în procesare {summary['pending']}")
    unparsed = [tx for tx in transactions if tx.get("kind") == "unparsed" or tx.get("amount") is None]
    if unparsed:
        problems.append(f"{len(unparsed)} transaction(s) had no amount")

    return {
        "label": label,
        "file": str(path),
        "account": field(text, "Număr cont"),
        "iban": field(text, "Cod IBAN"),
        "currency": field(text, "Valuta contului"),
        "period": [start, end],
        "cards": cards,
        "summary": summary,
        "reconciled": not problems,
        "problems": problems,
        "transactions": transactions,
    }


def clean(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def mark_internal(accounts: list[dict]) -> None:
    """Pair A2A moves between the statements passed in this run.

    An A2A that names an account number outside this set stays external,
    even when the amount matches another line.
    """
    own_accounts = {acct["account"] for acct in accounts if acct.get("account")}
    by_id: list[tuple[int, int]] = []
    for ai, acct in enumerate(accounts):
        for ti, tx in enumerate(acct["transactions"]):
            tx["internal"] = False
            if tx["kind"] == "a2a" and tx.get("amount") is not None:
                by_id.append((ai, ti))

    used: set[tuple[int, int]] = set()
    for ai, ti in by_id:
        tx = accounts[ai]["transactions"][ti]
        named = set(ACCOUNT_NO.findall(tx["description"]))
        named -= set(MASK.findall(tx["description"]))
        # card masks contain digits but not 8+ consecutive; account regex is \d{8,}
        foreign = {number for number in named if number not in own_accounts}
        own = {number for number in named if number in own_accounts}
        if foreign and not own:
            continue
        if own:
            tx["internal"] = True
            used.add((ai, ti))

    leftovers = []
    for ai, ti in by_id:
        if (ai, ti) in used:
            continue
        tx = accounts[ai]["transactions"][ti]
        named = set(ACCOUNT_NO.findall(tx["description"]))
        if any(number not in own_accounts for number in named):
            continue
        leftovers.append((ai, ti))

    for ai, ti in leftovers:
        tx = accounts[ai]["transactions"][ti]
        if tx["internal"] or tx["amount"] is None or tx["amount"] >= 0:
            continue
        best = None
        best_gap = 99
        for aj, tj in leftovers:
            other = accounts[aj]["transactions"][tj]
            if (aj, tj) == (ai, ti) or aj == ai or other["internal"] or other["amount"] is None:
                continue
            if other["amount"] <= 0 or abs(other["amount"] + tx["amount"]) > 0.01:
                continue
            gap = abs(days(tx["date"]) - days(other["date"]))
            if gap < best_gap:
                best = (aj, tj)
                best_gap = gap
        if best is not None and best_gap <= 2:
            tx["internal"] = True
            accounts[best[0]]["transactions"][best[1]]["internal"] = True


def days(iso: str) -> int:
    year, month, day = (int(part) for part in iso.split("-"))
    return year * 372 + month * 31 + day


def pairs_from_argv(argv: list[str]) -> list[tuple[str, Path]]:
    if not argv or argv[0] in {"-h", "--help"}:
        sys.stderr.write(
            "usage: parse_maib.py [--label NAME] file.pdf [--label NAME file.pdf ...]\n"
        )
        raise SystemExit(0)
    label = None
    pairs: list[tuple[str, Path]] = []
    index = 0
    while index < len(argv):
        token = argv[index]
        if token == "--label":
            if index + 1 >= len(argv):
                sys.stderr.write("--label needs a name\n")
                raise SystemExit(2)
            label = argv[index + 1]
            index += 2
            continue
        path = Path(token)
        pairs.append((label or path.stem, path))
        label = None
        index += 1
    return pairs


def main() -> None:
    pairs = pairs_from_argv(sys.argv[1:])

    accounts = []
    failed = False
    for name, path in pairs:
        if not path.is_file():
            sys.stderr.write(f"missing file: {path}\n")
            failed = True
            continue
        statement = parse_statement(path, name)
        failed = failed or not statement["reconciled"]
        accounts.append(statement)
    mark_internal(accounts)
    json.dump({"accounts": accounts}, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    if failed:
        for acct in accounts:
            for problem in acct["problems"]:
                sys.stderr.write(f"{acct['label']}: {problem}\n")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
