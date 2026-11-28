"""Campus Lost & Found: a menu-driven, CSV-backed item matching system."""
from __future__ import annotations

import csv
from collections import Counter
from datetime import date, datetime
from pathlib import Path

DATA_FILE = Path(__file__).with_name("items.csv")
FIELDS = ["id", "type", "name", "category", "color", "location", "date", "status"]
VALID_TYPES = {"lost", "found"}
VALID_STATUSES = {"open", "matched", "returned", "closed"}


 def load_items(path=DATA_FILE):
    """Load item records from CSV after checking its headers."""
    if not Path(path).exists():
        return []

    with open(path, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames:
            return []

        missing_fields = [field for field in FIELDS if field not in reader.fieldnames]

        if missing_fields:
            raise ValueError(
                "CSV is missing required columns: " + ", ".join(missing_fields)
            )

        return list(reader)


def save_items(items, path=DATA_FILE):
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(items)


def next_id(items, report_type):
    prefix = "L" if report_type == "lost" else "F"
    values = [int(item["id"][1:]) for item in items if item["id"].startswith(prefix) and item["id"][1:].isdigit()]
    return f"{prefix}{max(values, default=0) + 1:03d}"


def normalize_words(value):
    return {word for word in "".join(ch.lower() if ch.isalnum() else " " for ch in value).split() if len(word) > 1}


def parse_date(value):
    return datetime.strptime(value, "%Y-%m-%d").date()


def validate_record(record):
    missing = [field for field in ("type", "name", "category", "color", "location", "date") if not record.get(field, "").strip()]
    if missing:
        raise ValueError("Missing required field(s): " + ", ".join(missing))
    if record["type"].lower() not in VALID_TYPES:
        raise ValueError("Type must be Lost or Found.")
    if record.get("status", "open").lower() not in VALID_STATUSES:
        raise ValueError("Invalid status.")
    parse_date(record["date"])


def calculate_score(lost, found):
    """Score a lost/found pair using transparent, explainable rules."""
    score, reasons = 0, []
    if lost["category"].strip().lower() == found["category"].strip().lower():
        score += 25; reasons.append("same category (+25)")
    if normalize_words(lost["name"]) & normalize_words(found["name"]):
        score += 25; reasons.append("similar name (+25)")
    if lost["color"].strip().lower() == found["color"].strip().lower():
        score += 15; reasons.append("same color (+15)")
    if lost["location"].strip().lower() == found["location"].strip().lower():
        score += 20; reasons.append("same location (+20)")
    if abs((parse_date(lost["date"]) - parse_date(found["date"])).days) <= 2:
        score += 15; reasons.append("dates within two days (+15)")
    return score, reasons


def classify(score):
    if score >= 80:
        return "Strong"
    if score >= 50:
        return "Possible"
    return "Weak"


def find_matches(items):
    matches = []
    lost_items = [item for item in items if item["type"].lower() == "lost" and item["status"].lower() == "open"]
    found_items = [item for item in items if item["type"].lower() == "found" and item["status"].lower() == "open"]
    for lost in lost_items:
        for found in found_items:
            score, reasons = calculate_score(lost, found)
            matches.append({"lost_id": lost["id"], "found_id": found["id"], "score": score,
                            "label": classify(score), "reasons": "; ".join(reasons) or "no matching attributes"})
    return sorted(matches, key=lambda item: item["score"], reverse=True)


def search_items(items, query):
    query = query.strip().lower()
    return [item for item in items if query in " ".join(item[field].lower() for field in ("id", "name", "category", "color", "location", "status"))]


def summary(items):
    return {
        "total": len(items),
        "lost": sum(item["type"].lower() == "lost" for item in items),
        "found": sum(item["type"].lower() == "found" for item in items),
        "open": sum(item["status"].lower() == "open" for item in items),
        "by_category": Counter(item["category"].title() for item in items),
        "by_location": Counter(item["location"].title() for item in items),
    }


def display_records(records):
    if not records:
        print("No records found."); return
    for item in records:
        print(f"{item['id']} | {item['type'].title():5} | {item['name']} | {item['category']} | {item['color']} | {item['location']} | {item['date']} | {item['status']}")


def add_item_interactive(items):
    report_type = input("Type (Lost/Found): ").strip().lower()
    record = {"id": next_id(items, report_type), "type": report_type, "name": input("Item name: ").strip(),
              "category": input("Category: ").strip(), "color": input("Color: ").strip(),
              "location": input("Location: ").strip(), "date": input("Date (YYYY-MM-DD): ").strip(), "status": "open"}
    validate_record(record); items.append(record); save_items(items); print(f"Saved report {record['id']}.")


def run_menu():
    items = load_items()
    while True:
        print("\n1 Add  2 View  3 Search  4 Matches  5 Update status  6 Summary  7 Exit")
        choice = input("Choose an option: ").strip()
        try:
            if choice == "1": add_item_interactive(items)
            elif choice == "2": display_records(items)
            elif choice == "3": display_records(search_items(items, input("Search: ")))
            elif choice == "4":
                for match in find_matches(items): print(f"{match['lost_id']} <> {match['found_id']}: {match['score']}/100 {match['label']} - {match['reasons']}")
            elif choice == "5":
                report_id, status = input("Report ID: ").strip().upper(), input("New status (open/matched/returned/closed): ").strip().lower()
                if status not in VALID_STATUSES: raise ValueError("Invalid status.")
                record = next((item for item in items if item["id"] == report_id), None)
                if not record: raise ValueError("Report ID not found.")
                record["status"] = status; save_items(items); print("Status updated.")
            elif choice == "6":
                info = summary(items); print(f"Total: {info['total']} | Lost: {info['lost']} | Found: {info['found']} | Open: {info['open']}")
                print("By category:", dict(info["by_category"]))
            elif choice == "7": print("Goodbye."); break
            else: print("Please choose a number from 1 to 7.")
        except ValueError as error:
            print("Input error:", error)


if __name__ == "__main__":
    run_menu()
