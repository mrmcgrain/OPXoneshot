"""Check embedded module bindings without imports or wireless operations."""
import ast
from pathlib import Path
import types
import unittest
from unittest.mock import Mock, patch

SOURCE = Path(__file__).resolve().parents[1] / 'oneshot.py'


def load_constructors():
    tree = ast.parse(SOURCE.read_text(encoding='utf-8'))
    nodes = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name in ('_SrcModule', 'Initialize'):
            nodes.append(node)
        elif isinstance(node, ast.Assign) and any(
            ast.unparse(target) == 'src' or ast.unparse(target).startswith('src.')
            for target in node.targets
        ):
            nodes.append(node)
    namespace = {'types': types, 'BruteforceStatus': Mock()}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(SOURCE), 'exec'),
         namespace)
    return namespace['src']


class ConstructorNamespaceTests(unittest.TestCase):
    def test_connection_and_bruteforce_use_distinct_constructors(self):
        src = load_constructors()
        connection = src.wps.connection.Initialize
        brute = src.wps.bruteforce.Initialize
        self.assertIsNot(connection, brute)
        self.assertTrue(callable(getattr(connection, 'singleConnection', None)))
        self.assertTrue(callable(getattr(brute, 'smartBruteforce', None)))

    def test_bruteforce_constructs_connection_without_recursion(self):
        src = load_constructors()
        connection = src.wps.connection.Initialize
        brute = src.wps.bruteforce.Initialize
        self.assertIsNot(connection, brute)
        src.wps.connection.ConnectionStatus = Mock()
        src.wps.generator.WPSpin = Mock()
        # Never execute the connection initializer: it starts wpa_supplicant.
        with patch.object(connection, '__init__', return_value=None) as initialize:
            instance = brute('offline-test-interface')
            # No resources were opened by the mocked initializer.
            instance.CONNECTION._cleanup = Mock()
        self.assertIsInstance(instance.CONNECTION, connection)
        initialize.assert_called_once_with('offline-test-interface')


if __name__ == '__main__':
    unittest.main()
