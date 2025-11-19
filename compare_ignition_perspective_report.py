"""
Generate a diff report between two Ignition Perspective projects.

Usage:
    python compare_ignition_perspective_report.py <ProjectA_Path> <ProjectB_Path> [--out report.md]

Example:
    python compare_ignition_perspective_report.py C:\Dev\ProjA C:\Dev\ProjB --out diff_report.md
"""

import os
import json
import sys
import argparse
from datetime import datetime
from deepdiff import DeepDiff

PERSPECTIVE_VIEWS_SUBPATH = os.path.join("com.inductiveautomation.perspective", "views")


def load_views(project_path):
    """
    Recursively load all Perspective view JSON files from a project.
    Returns a dict: { relative_path_from_views_root : parsed_json }
    """
    views = {}
    views_root = os.path.join(project_path, PERSPECTIVE_VIEWS_SUBPATH)

    if not os.path.isdir(views_root):
        print(f"[WARN] Perspective views folder not found in: {views_root}")
        return views

    for root, dirs, files in os.walk(views_root):
        for filename in files:
            if not filename.endswith(".json"):
                continue

            full_path = os.path.join(root, filename)
            rel_path = os.path.relpath(full_path, views_root).replace("\\", "/")

            try:
                with open(full_path, "r", encoding="utf-8") as f:
                    views[rel_path] = json.load(f)
            except Exception as e:
                print(f"[ERROR] Failed to read JSON from {full_path}: {e}")

    return views


def generate_report(project_a, project_b, out_file):
    views_a = load_views(project_a)
    views_b = load_views(project_b)

    all_view_paths = sorted(set(views_a.keys()).union(views_b.keys()))

    only_in_a = [v for v in all_view_paths if v in views_a and v not in views_b]
    only_in_b = [v for v in all_view_paths if v in views_b and v not in views_a]
    in_both   = [v for v in all_view_paths if v in views_a and v in views_b]

    changed_views = {}

    # Compare views present in both projects
    for view_path in in_both:
        diff = DeepDiff(
            views_a[view_path],
            views_b[view_path],
            ignore_order=True
        )
        if diff:
            changed_views[view_path] = diff

    # Start building Markdown report
    lines = []

    lines.append("# Ignition Perspective Diff Report")
    lines.append("")
    lines.append(f"- Generated: `{datetime.now().isoformat(timespec='seconds')}`")
    lines.append(f"- Project A: `{os.path.abspath(project_a)}`")
    lines.append(f"- Project B: `{os.path.abspath(project_b)}`")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append(f"- Views only in Project A: **{len(only_in_a)}**")
    lines.append(f"- Views only in Project B: **{len(only_in_b)}**")
    lines.append(f"- Views present in both: **{len(in_both)}**")
    lines.append(f"- Views with differences: **{len(changed_views)}**")
    lines.append("")

    # Views only in A
    lines.append("## Views only in Project A")
    lines.append("")
    if only_in_a:
        for v in only_in_a:
            lines.append(f"- `{v}`")
    else:
        lines.append("_None_")
    lines.append("")

    # Views only in B
    lines.append("## Views only in Project B")
    lines.append("")
    if only_in_b:
        for v in only_in_b:
            lines.append(f"- `{v}`")
    else:
        lines.append("_None_")
    lines.append("")

    # Changed views
    lines.append("## Views with differences")
    lines.append("")
    if not changed_views:
        lines.append("_None_")
    else:
        for view_path, diff in changed_views.items():
            lines.append(f"### `{view_path}`")
            lines.append("")
            # Dump DeepDiff output as a code block (human-readable)
            lines.append("```text")
            lines.append(diff.pretty())
            lines.append("```")
            lines.append("")

    # Write to file
    with open(out_file, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"[OK] Diff report written to: {out_file}")


def main():
    parser = argparse.ArgumentParser(description="Compare two Ignition Perspective projects and generate a Markdown diff report.")
    parser.add_argument("project_a", help="Path to Project A root folder (unpacked export).")
    parser.add_argument("project_b", help="Path to Project B root folder (unpacked export).")
    parser.add_argument("--out", "-o", default="ignition_diff_report.md", help="Output report file (Markdown).")

    args = parser.parse_args()

    if not os.path.isdir(args.project_a):
        print(f"[ERROR] Project A path is not a directory: {args.project_a}")
        sys.exit(1)

    if not os.path.isdir(args.project_b):
        print(f"[ERROR] Project B path is not a directory: {args.project_b}")
        sys.exit(1)

    generate_report(args.project_a, args.project_b, args.out)


if __name__ == "__main__":
    main()
