import sys
import os
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from papermind.retrieve import _parse_pages, _count_pages


class TestParsePages:
    def test_single_page(self):
        assert _parse_pages('5') == [5]

    def test_range(self):
        assert _parse_pages('3-7') == [3, 4, 5, 6, 7]

    def test_multiple(self):
        assert _parse_pages('1,3,5') == [1, 3, 5]

    def test_mixed(self):
        assert _parse_pages('1,3-5,8') == [1, 3, 4, 5, 8]

    def test_sorted_unique(self):
        assert _parse_pages('5,3,5,1') == [1, 3, 5]

    def test_invalid_range(self):
        try:
            _parse_pages('7-3')
            assert False, "Should raise ValueError"
        except ValueError:
            pass

    def test_whitespace(self):
        assert _parse_pages(' 3 - 5 ') == [3, 4, 5]


class TestCountPages:
    def test_from_page_count(self):
        assert _count_pages({'page_count': 10}) == 10

    def test_from_pages_list(self):
        assert _count_pages({'pages': [{'page': 1}, {'page': 2}]}) == 2

    def test_fallback(self):
        with pytest.raises(FileNotFoundError):
            _count_pages({'path': 'nonexistent.pdf'})
