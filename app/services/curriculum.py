"""
Curriculum Service.
Parses Learning Outcomes from Excel files into a structured hierarchy.
Provides lookup and search functions for the agentic system.

Structure:
    Domain
    └── Subdomain
        └── Learning Outcome (LO code + description)

Data Format (both Excel files):
    - Row 1: Title or empty (SKIP)
    - Row 2: Headers → ['Domain', 'Learning Outcome']
    - Row 3+: Data rows
    - Column A: Domain + Subdomain combined string
    - Column B: Learning Outcome (code + description)
"""

import json
import os
import re
import openpyxl
from typing import Optional
from app.config import settings


class CurriculumService:
    """
    Manages curriculum data: Domains, Subdomains, and Learning Outcomes.

    The curriculum is parsed from Excel files and stored as a structured
    dictionary for fast lookup and LLM-friendly formatting.
    """

    def __init__(self):
        """Initialize with empty data. Call load() to populate."""
        self.domains: dict = {}           # Full structured hierarchy
        self.all_los: list[dict] = []     # Flat list of all LOs
        self.test_los: list[dict] = []    # Test/related LOs (subset)
        self._loaded = False

    def load(self) -> None:
        """
        Load curriculum from Excel files.
        If a pre-built JSON cache exists, load from that instead (faster).
        """
        cache_path = settings.CURRICULUM_PATH

        # Try loading from cache first
        if os.path.exists(cache_path):
            print(f"[Curriculum] Loading from cache: {cache_path}")
            with open(cache_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.domains = data.get("domains", {})
            self.all_los = data.get("all_los", [])
            self.test_los = data.get("test_los", [])
            self._loaded = True
            print(f"[Curriculum] Loaded {len(self.all_los)} LOs, "
                  f"{len(self.test_los)} test LOs")
            return

        # Parse from Excel files
        print("[Curriculum] Parsing from Excel files...")
        self._parse_excel_lo(settings.LO_EXCEL_PATH, is_test=False)
        self._parse_excel_lo(
            settings.TEST_LO_EXCEL_PATH,
            is_test=True,
        )
        self._loaded = True

        # Save cache for faster future loads
        self._save_cache(cache_path)
        print(f"[Curriculum] Parsed {len(self.all_los)} LOs, "
              f"{len(self.test_los)} test LOs")

    def _parse_excel_lo(self, filepath: str, is_test: bool = False) -> None:
        """
        Parse an Excel file containing Learning Outcomes.

        Both LO.xlsx and test_lo.xlsx share this format:
            Row 1: Title row or empty → SKIP
            Row 2: Headers ['Domain', 'Learning Outcome'] → SKIP
            Row 3+: Data rows
                Column A (index 0): "Domain X: Name. Subdomain X.Y: Name"
                Column B (index 1): LO code + description

        LO formats handled:
            "Learning Outcome 6.5.3.1.1: Describing the changes..."
            "6.5.2.1.1 Exploring the physical properties..."
        """
        if not os.path.exists(filepath):
            print(f"[Curriculum] WARNING: File not found: {filepath}")
            return

        wb = openpyxl.load_workbook(filepath)
        ws = wb[wb.sheetnames[0]]  # Use first sheet

        print(f"[Curriculum] Parsing: {filepath} "
              f"({ws.max_row} rows, sheet: '{wb.sheetnames[0]}')")

        # Data starts from Row 3 (Row 1 = title/empty, Row 2 = headers)
        data_start_row = 3
        parsed_count = 0

        for row_idx in range(data_start_row, ws.max_row + 1):
            cell_a = ws.cell(row=row_idx, column=1).value  # Domain column
            cell_b = ws.cell(row=row_idx, column=2).value  # LO column

            # Skip empty rows
            if not cell_a and not cell_b:
                continue

            domain_raw = str(cell_a or "").strip()
            lo_raw = str(cell_b or "").strip()

            # Skip if both are empty or if it's a repeated header
            if not domain_raw or not lo_raw:
                continue
            if domain_raw.lower() == "domain" and lo_raw.lower() == "learning outcome":
                continue

            # Parse domain and subdomain
            domain_name, subdomain_name = self._parse_domain_string(domain_raw)

            # Parse LO code and description
            lo_code, lo_description = self._parse_lo_string(lo_raw)

            # Build the LO entry
            lo_entry = {
                "domain": domain_name,
                "subdomain": subdomain_name,
                "lo_code": lo_code,
                "lo_description": lo_description,
                "full_text": lo_raw,
                "source": "test_lo" if is_test else "overall_lo",
            }

            # Add to flat lists
            if is_test:
                self.test_los.append(lo_entry)
            self.all_los.append(lo_entry)

            # Add to hierarchical structure
            if domain_name not in self.domains:
                self.domains[domain_name] = {"subdomains": {}}

            domain_data = self.domains[domain_name]
            if subdomain_name not in domain_data["subdomains"]:
                domain_data["subdomains"][subdomain_name] = {
                    "learning_outcomes": []
                }

            # Avoid duplicates (same LO might appear in both files)
            existing_codes = [
                lo["lo_code"]
                for lo in domain_data["subdomains"][subdomain_name]["learning_outcomes"]
            ]
            if lo_code not in existing_codes or lo_code == "":
                # Allow empty codes (shouldn't happen but safety)
                domain_data["subdomains"][subdomain_name]["learning_outcomes"].append(
                    lo_entry
                )

            parsed_count += 1

        print(f"[Curriculum] Parsed {parsed_count} LOs from {filepath}")

    def _parse_domain_string(self, domain_str: str) -> tuple[str, str]:
        """
        Parse a combined domain/subdomain string.

        Input examples:
            "Domain 2: Physical Sciences. Subdomain 2.1: Matter and its Interactions"
            "Domain 3: Earth and Space Sciences. Subdomain 3.1: The Universe and the Solar System"
            "Domain 1: Life Sciences. Subdomain 1.3: Ecosystems and Their Interactions"

        Returns:
            ("Domain 2: Physical Sciences",
             "Subdomain 2.1: Matter and its Interactions")
        """
        domain_name = domain_str
        subdomain_name = "General"

        # Split on ". Subdomain" (with period and space before "Subdomain")
        # Handle variations in spacing/casing
        pattern = r"\.\s*[Ss]ubdomain"
        match = re.search(pattern, domain_str)

        if match:
            split_pos = match.start()
            domain_name = domain_str[:split_pos].strip()
            subdomain_part = domain_str[split_pos + 1:].strip()  # Skip the "."
            subdomain_name = subdomain_part
        else:
            # Try splitting on just "Subdomain" without period
            if "Subdomain" in domain_str or "subdomain" in domain_str:
                for sep in ["Subdomain", "subdomain"]:
                    if sep in domain_str:
                        parts = domain_str.split(sep, 1)
                        domain_name = parts[0].strip().rstrip(".")
                        subdomain_name = f"Subdomain{parts[1]}"
                        break

        return domain_name, subdomain_name

    def _parse_lo_string(self, lo_str: str) -> tuple[str, str]:
        """
        Parse a Learning Outcome string into code and description.

        Input examples:
            "Learning Outcome 6.5.3.1.1: Describing the changes in the appearance..."
            "6.5.2.1.1 Exploring the physical properties of matter..."
            "Learning Outcome 6.5.3.1.4 Determining the characteristics..."

        Returns:
            ("6.5.3.1.1", "Describing the changes in the appearance...")
        """
        cleaned = lo_str.strip()

        # Remove "Learning Outcome " prefix (case-insensitive)
        prefix_pattern = r"^[Ll]earning\s+[Oo]utcome\s+"
        cleaned = re.sub(prefix_pattern, "", cleaned)

        # Extract LO code: pattern like X.X.X.X.X (with optional trailing dot)
        # Code is followed by either ":" or space then text
        code_pattern = r"^(\d+(?:\.\d+){2,4})\.?[:\s]\s*(.*)"
        match = re.match(code_pattern, cleaned, re.DOTALL)

        if match:
            lo_code = match.group(1).strip().rstrip(".")
            lo_description = match.group(2).strip()
            return lo_code, lo_description

        # Fallback: no code found
        return "", cleaned

    def _save_cache(self, cache_path: str) -> None:
        """Save parsed curriculum to JSON cache for faster future loads."""
        data = {
            "domains": self.domains,
            "all_los": self.all_los,
            "test_los": self.test_los,
        }
        os.makedirs(os.path.dirname(cache_path) or ".", exist_ok=True)
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"[Curriculum] Cache saved to: {cache_path}")

    # ── Public Query Methods ──

    def get_all_domains(self) -> list[str]:
        """Return list of all domain names."""
        return list(self.domains.keys())

    def get_subdomains(self, domain: str) -> list[str]:
        """Return subdomains for a given domain."""
        if domain in self.domains:
            return list(self.domains[domain]["subdomains"].keys())
        return []

    def get_learning_outcomes(self, domain: str, subdomain: str) -> list[dict]:
        """Return learning outcomes for a given domain and subdomain."""
        if domain in self.domains:
            subs = self.domains[domain]["subdomains"]
            if subdomain in subs:
                return subs[subdomain]["learning_outcomes"]
        return []

    def get_formatted_curriculum(self) -> str:
        """
        Return the entire curriculum as a nicely formatted string.
        Useful for including in LLM prompts so it can reason over all topics.
        """
        lines = []
        for domain_name, domain_data in self.domains.items():
            lines.append(f"\n📘 {domain_name}")
            for sub_name, sub_data in domain_data["subdomains"].items():
                lines.append(f"  📗 {sub_name}")
                for lo in sub_data["learning_outcomes"]:
                    code = lo["lo_code"]
                    desc = lo["lo_description"]
                    if code:
                        lines.append(f"    • [{code}] {desc}")
                    else:
                        lines.append(f"    • {desc}")
        return "\n".join(lines)

    def get_formatted_test_los(self) -> str:
        """
        Return only test LOs as a formatted string.
        These are the LOs that have matching book chunks.
        """
        lines = ["📋 Available Learning Outcomes (with book content):"]
        for lo in self.test_los:
            code = lo["lo_code"]
            desc = lo["lo_description"]
            domain = lo["domain"]
            subdomain = lo["subdomain"]
            lines.append(f"\n  📘 {domain} → {subdomain}")
            if code:
                lines.append(f"    • [{code}] {desc}")
            else:
                lines.append(f"    • {desc}")
        return "\n".join(lines)

    def search_los(self, query: str) -> list[dict]:
        """
        Simple keyword search across all LOs.
        Returns LOs where any query word matches domain, subdomain, or description.
        """
        query_lower = query.lower()
        query_words = [w for w in query_lower.split() if len(w) > 2]
        results = []

        for lo in self.all_los:
            searchable = (
                f"{lo['domain']} {lo['subdomain']} "
                f"{lo['lo_code']} {lo['lo_description']}"
            ).lower()
            # Score by number of matching words
            matches = sum(1 for word in query_words if word in searchable)
            if matches > 0:
                results.append({**lo, "_match_score": matches})

        # Sort by match score descending
        results.sort(key=lambda x: x["_match_score"], reverse=True)
        return results

    def find_los_by_codes(self, codes: list[str]) -> list[dict]:
        """
        Find specific LOs by their codes.
        E.g., find_los_by_codes(["6.5.2.1.1", "6.5.2.1.2"])
        """
        return [lo for lo in self.all_los if lo["lo_code"] in codes]


# Singleton instance
curriculum_service = CurriculumService()