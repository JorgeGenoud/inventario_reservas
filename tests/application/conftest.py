"""Configuration for application layer tests."""
import sys
import os

# Ensure the project root is in sys.path
project_root = os.path.abspath(
    os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)
)
if project_root not in sys.path:
    sys.path.insert(0, project_root)