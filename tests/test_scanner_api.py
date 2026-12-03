"""Offline regression tests for the scanner API; no wireless operations."""
import ast
from pathlib import Path
import unittest
from unittest.mock import Mock


SOURCE = Path(__file__).resolve().parents[1] / 'oneshot.py'


def load_scanner_class():
    # Isolate the real class from CLI initialization and dependency installers.
    tree = ast.parse(SOURCE.read_text(encoding='utf-8'))
    scanner = next(node for node in tree.body
                   if isinstance(node, ast.ClassDef) and node.name == 'WiFiScanner')
    namespace = {}
    exec(compile(ast.Module(body=[scanner], type_ignores=[]), str(SOURCE), 'exec'),
         namespace)
    return namespace['WiFiScanner']


class ScannerApiTests(unittest.TestCase):
    def test_scan_networks_returns_network_dicts_in_scan_order(self):
        scanner_class = load_scanner_class()
        scanner = scanner_class.__new__(scanner_class)
        first = {'ESSID': 'Lab A', 'BSSID': '02:00:00:00:00:01', 'Level': -40}
        second = {'ESSID': 'Lab B', 'BSSID': '02:00:00:00:00:02', 'Level': -60}
        scanner._iwScanner = Mock(return_value={1: first, 2: second})
        self.assertEqual(scanner.scanNetworks(), [first, second])
        scanner._iwScanner.assert_called_once_with()

    def test_empty_or_failed_scan_returns_empty_list(self):
        scanner_class = load_scanner_class()
        for result in ({}, False, None):
            with self.subTest(result=result):
                scanner = scanner_class.__new__(scanner_class)
                scanner._iwScanner = Mock(return_value=result)
                self.assertEqual(scanner.scanNetworks(), [])
                scanner._iwScanner.assert_called_once_with()


if __name__ == '__main__':
    unittest.main()
