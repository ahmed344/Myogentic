import csv
import io

from .models import DEFINITIONS, GRADED_FINDINGS, V3_FINDING_TYPES


def wide_reviews_csv(reviews):
    patterns = [pattern["id"] for pattern in DEFINITIONS["patterns"]]
    columns = ["review_id", "slide_id", "doctor", "status", "revision", "schema_version",
               "overall_annotation", "overall_confidence", "main_pattern", "overall_extent"]
    for pattern in patterns:
        columns.extend((f"{pattern}_presence", f"{pattern}_severity", f"{pattern}_confidence"))
    for finding in GRADED_FINDINGS:
        columns.extend((f"{finding}_presence", f"{finding}_grade"))
    columns.append("has_regions")

    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=columns)
    writer.writeheader()
    for review in reviews:
        doc = review["assessment"]
        row = {key: review[key] for key in ("review_id", "slide_id", "doctor", "revision")}
        # Doctor is the only free-text column. Preserve formula escaping for spreadsheet imports.
        if row["doctor"].lstrip().startswith(("=", "+", "-", "@")):
            row["doctor"] = "'" + row["doctor"]
        row.update(status=doc["status"], schema_version=doc["schema_version"], overall_annotation=doc["overall"],
                   overall_confidence=doc["certainty"], overall_extent=doc["extent"],
                   main_pattern="unassessed" if doc["dominant"] == "none" else doc["dominant"],
                   has_regions="TRUE" if review["has_regions"] else "FALSE")
        for pattern in patterns:
            values = doc["patterns"][pattern]
            row[f"{pattern}_presence"] = values["presence"]
            row[f"{pattern}_severity"] = values["severity"]
            row[f"{pattern}_confidence"] = values["certainty"]

        presence = dict(doc["findings"])
        if doc["schema_version"] == "3.0":
            # A selected subtype qualified the group's presence. Only the group was graded.
            for group, subtypes in V3_FINDING_TYPES.items():
                for subtype in subtypes:
                    presence[subtype] = presence[group] if subtype in doc["finding_types"][group] else "unassessed"
        grades = doc.get("finding_grades", {})
        for finding in GRADED_FINDINGS:
            row[f"{finding}_presence"] = presence.get(finding, "not_in_schema")
            row[f"{finding}_grade"] = grades.get(finding, "not_in_schema")
        writer.writerow(row)
    return output.getvalue()
