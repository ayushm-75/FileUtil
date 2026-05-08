"""
CLI tool for PDF operations.
Runs in a separate process to isolate pikepdf from Qt threading issues.
"""
import sys
import os
import json

# Ensure the project root is in the path
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from modules.pdf_unlocker.unlocker import unlock_pdf, inspect_pdf_security


def main():
    if len(sys.argv) < 3:
        print(json.dumps({"success": False, "warnings": ["Invalid arguments"]}))
        sys.exit(1)

    action = sys.argv[1]
    input_path = sys.argv[2]
    output_path = sys.argv[3] if len(sys.argv) > 3 else ""
    password = sys.argv[4] if len(sys.argv) > 4 else ""

    try:
        if action == "unlock":
            result = unlock_pdf(input_path, output_path, password)
        elif action == "inspect":
            result = inspect_pdf_security(input_path, password)
        else:
            result = {"success": False, "warnings": [f"Unknown action: {action}"]}

        # Output result as JSON
        print(json.dumps(result, ensure_ascii=False, default=str))
        sys.exit(0)

    except Exception as e:
        print(json.dumps({
            "success": False,
            "warnings": [f"CLI error: {type(e).__name__}: {str(e)}"]
        }))
        sys.exit(1)


if __name__ == "__main__":
    main()