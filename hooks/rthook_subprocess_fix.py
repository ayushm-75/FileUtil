"""
Runtime hook: fix sys.executable for subprocess calls in frozen builds.
The PDF unlocker uses subprocess to run cli_tool.py.
In a frozen build, we use the bundled exe with a special flag instead.
"""
import sys
import os

# Store the original frozen exe path
if getattr(sys, 'frozen', False):
    sys._frozen_exe = sys.executable