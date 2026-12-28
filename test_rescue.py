import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import rescue


class OutputTests(unittest.TestCase):
    @patch('sys.argv', ['rescue.py'])
    def test_redirected_results(self):
        url = 'https://github.com/example/tool/issues/1'
        result = f'example/tool · MIT · 2021-01-01 → 2026-01-01\n  #1 🐛 修复\n  {url}'
        for encoding in ('cp1252', 'gbk', 'utf-8'):
            with self.subTest(encoding=encoding):
                buffer = io.BytesIO()
                with io.TextIOWrapper(buffer, encoding=encoding, newline='') as stream:
                    results = patch.object(rescue, 'candidates', return_value=[result, 'next'])
                    with redirect_stdout(stream), results:
                        rescue.main()
                    expected = (result + '\nnext\n').encode(encoding, 'backslashreplace')
                    self.assertEqual(buffer.getvalue(), expected)
