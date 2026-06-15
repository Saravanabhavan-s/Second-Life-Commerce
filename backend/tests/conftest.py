"""Pytest configuration for backend tests."""

import os
import sys

# Ensure the backend directory is on the path so `app` package is importable
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
