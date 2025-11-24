#!/usr/bin/env python3
"""
Setup verification script for DoughZone Dashboard.
Checks that all dependencies, files, and data structure are in place.
"""

import sys
import os
from pathlib import Path
import subprocess

class SetupChecker:
    def __init__(self):
        self.checks_passed = 0
        self.checks_failed = 0
        self.base_dir = Path(__file__).parent

    def print_header(self, text):
        print(f"\n{'='*60}")
        print(f"  {text}")
        print(f"{'='*60}")

    def print_check(self, name, passed, message=""):
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status:10} | {name}")
        if message:
            print(f"           | {message}")
        if passed:
            self.checks_passed += 1
        else:
            self.checks_failed += 1

    def check_python_version(self):
        """Check Python version is 3.8+"""
        version = sys.version_info
        passed = version.major >= 3 and version.minor >= 8
        self.print_check(
            "Python version",
            passed,
            f"Found Python {version.major}.{version.minor}.{version.micro}"
        )
        return passed

    def check_required_files(self):
        """Check that all required Python files exist"""
        required_files = [
            "database.py",
            "import_data.py",
            "app.py",
            "requirements.txt"
        ]
        all_exist = True
        for file in required_files:
            path = self.base_dir / file
            exists = path.exists()
            self.print_check(
                f"File: {file}",
                exists,
                f"Path: {path}"
            )
            all_exist = all_exist and exists
        return all_exist

    def check_data_directory(self):
        """Check data directory structure"""
        data_dir = self.base_dir / "data"
        exists = data_dir.exists()
        self.print_check(
            "Data directory exists",
            exists,
            f"Path: {data_dir}"
        )

        if exists:
            # Check for location subdirectories
            locations = [d for d in data_dir.iterdir() if d.is_dir()]
            self.print_check(
                "Location directories found",
                len(locations) > 0,
                f"Found {len(locations)} location(s): {', '.join([d.name for d in locations[:5]])}"
            )

            # Check for date subdirectories
            date_dirs = []
            for loc in locations:
                date_dirs.extend([d for d in loc.iterdir() if d.is_dir()])

            self.print_check(
                "Date directories found",
                len(date_dirs) > 0,
                f"Found {len(date_dirs)} date folder(s)"
            )

            # Check for data files
            csv_files = list(data_dir.rglob("*.csv"))
            xlsx_files = list(data_dir.rglob("*.xlsx"))

            self.print_check(
                "CSV files found",
                len(csv_files) > 0,
                f"Found {len(csv_files)} CSV file(s)"
            )

            self.print_check(
                "Excel files found",
                len(xlsx_files) > 0,
                f"Found {len(xlsx_files)} Excel file(s)"
            )

        return exists

    def check_dependencies(self):
        """Check that required packages are installed"""
        required_packages = [
            ("streamlit", "Streamlit"),
            ("pandas", "Pandas"),
            ("plotly", "Plotly"),
            ("openpyxl", "OpenPyXL (Excel support)")
        ]

        all_installed = True
        for package, display_name in required_packages:
            try:
                __import__(package)
                self.print_check(f"Package: {display_name}", True)
            except ImportError:
                self.print_check(
                    f"Package: {display_name}",
                    False,
                    f"Install with: pip install {package}"
                )
                all_installed = False

        return all_installed

    def check_git_config(self):
        """Check Git configuration"""
        try:
            result = subprocess.run(
                ["git", "status"],
                cwd=self.base_dir,
                capture_output=True,
                text=True
            )
            is_git_repo = result.returncode == 0
            self.print_check(
                "Git repository",
                is_git_repo,
                "Repository initialized" if is_git_repo else "Not a Git repo"
            )

            if is_git_repo:
                # Check git config
                result = subprocess.run(
                    ["git", "config", "user.name"],
                    cwd=self.base_dir,
                    capture_output=True,
                    text=True
                )
                has_user = result.returncode == 0 and result.stdout.strip()
                self.print_check(
                    "Git user configured",
                    has_user,
                    f"User: {result.stdout.strip()}" if has_user else "Configure with: git config user.name"
                )
        except FileNotFoundError:
            self.print_check("Git installed", False, "Git not found in PATH")

    def check_database(self):
        """Check if database exists"""
        db_path = self.base_dir / "doughzone_analytics.db"
        exists = db_path.exists()
        self.print_check(
            "Database file exists",
            exists,
            "Run 'python import_data.py' to create" if not exists else f"Path: {db_path}"
        )

        if exists:
            try:
                import sqlite3
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM orders")
                order_count = cursor.fetchone()[0]
                conn.close()
                self.print_check(
                    "Database readable",
                    True,
                    f"Contains {order_count} order(s)"
                )
            except Exception as e:
                self.print_check(
                    "Database readable",
                    False,
                    f"Error: {e}"
                )

    def check_streamlit_config(self):
        """Check Streamlit configuration"""
        streamlit_dir = self.base_dir / ".streamlit"
        exists = streamlit_dir.exists()
        self.print_check(
            "Streamlit config directory",
            True,  # Optional
            "Optional - auto-created by Streamlit" if not exists else f"Found: {streamlit_dir}"
        )

    def run_all_checks(self):
        """Run all setup checks"""
        self.print_header("DOUGHZONE DASHBOARD - SETUP CHECK")

        print("\n1. PYTHON ENVIRONMENT")
        self.check_python_version()

        print("\n2. REQUIRED FILES")
        self.check_required_files()

        print("\n3. DATA STRUCTURE")
        self.check_data_directory()

        print("\n4. DEPENDENCIES")
        self.check_dependencies()

        print("\n5. GIT CONFIGURATION")
        self.check_git_config()

        print("\n6. DATABASE")
        self.check_database()

        print("\n7. STREAMLIT")
        self.check_streamlit_config()

        # Summary
        self.print_header("SUMMARY")
        total = self.checks_passed + self.checks_failed
        print(f"Checks passed: {self.checks_passed}/{total}")
        print(f"Checks failed: {self.checks_failed}/{total}")

        if self.checks_failed == 0:
            print("\n✓ All checks passed! You're ready to go.")
            print("\nNext steps:")
            print("  1. python import_data.py    (if database doesn't exist)")
            print("  2. streamlit run app.py")
            return 0
        else:
            print(f"\n✗ {self.checks_failed} check(s) failed. See above for details.")
            return 1


def main():
    checker = SetupChecker()
    exit_code = checker.run_all_checks()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
