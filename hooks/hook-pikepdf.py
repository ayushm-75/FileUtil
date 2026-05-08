"""
PyInstaller hook for pikepdf.
Collects all pikepdf binaries and data files.
"""
from PyInstaller.utils.hooks import collect_all

datas, binaries, hiddenimports = collect_all('pikepdf')