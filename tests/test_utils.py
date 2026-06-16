import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from papermind.utils import (
    extract_json, sanitize_filename, list_to_tree, write_node_id,
    structure_to_list, get_leaf_nodes, convert_physical_index_to_int,
    convert_page_to_int, remove_fields, format_structure, reorder_dict,
    count_tokens
)


class TestExtractJson:
    def test_direct_json(self):
        assert extract_json('{"a": 1}') == {"a": 1}

    def test_code_block_json(self):
        assert extract_json('```json\n{"a": 1}\n```') == {"a": 1}

    def test_wrapped_json(self):
        assert extract_json('text ```json\n{"a": 1}\n``` more') == {"a": 1}

    def test_invalid_json(self):
        assert extract_json('not json') == {}

    def test_none_replaced(self):
        result = extract_json('{"a": null}')
        assert result == {"a": None}

    def test_trailing_comma(self):
        result = extract_json('{"a": 1,}')
        assert result == {"a": 1}

    def test_nested_json(self):
        result = extract_json('{"a": {"b": 2}}')
        assert result == {"a": {"b": 2}}

    def test_list_json(self):
        result = extract_json('[1, 2, 3]')
        assert result == [1, 2, 3]


class TestSanitizeFilename:
    def test_slash(self):
        assert '/' not in sanitize_filename('test/file.pdf')

    def test_windows_chars(self):
        result = sanitize_filename('test<>:"/\\|?*file.pdf')
        for c in '<>:"/\\|?*':
            assert c not in result

    def test_normal_filename(self):
        assert sanitize_filename('document.pdf') == 'document.pdf'

    def test_spaces_preserved(self):
        assert sanitize_filename('my document.pdf') == 'my document.pdf'


class TestListToTree:
    def test_flat_list(self):
        data = [
            {"structure": "1", "title": "A", "start_index": 1, "end_index": 5},
            {"structure": "2", "title": "B", "start_index": 6, "end_index": 10},
        ]
        tree = list_to_tree(data)
        assert len(tree) == 2
        assert tree[0]['title'] == 'A'
        assert tree[1]['title'] == 'B'

    def test_nested_list(self):
        data = [
            {"structure": "1", "title": "A", "start_index": 1, "end_index": 10},
            {"structure": "1.1", "title": "A.1", "start_index": 2, "end_index": 5},
            {"structure": "1.2", "title": "A.2", "start_index": 6, "end_index": 10},
            {"structure": "2", "title": "B", "start_index": 11, "end_index": 15},
        ]
        tree = list_to_tree(data)
        assert len(tree) == 2
        assert len(tree[0]['nodes']) == 2
        assert tree[0]['nodes'][0]['title'] == 'A.1'

    def test_empty_list(self):
        assert list_to_tree([]) == []


class TestWriteNodeId:
    def test_flat_list(self):
        data = [{"title": "A"}, {"title": "B"}]
        write_node_id(data)
        assert data[0]['node_id'] == '0000'
        assert data[1]['node_id'] == '0001'

    def test_nested_list(self):
        data = [{"title": "A", "nodes": [{"title": "A.1"}]}, {"title": "B"}]
        write_node_id(data)
        assert data[0]['node_id'] == '0000'
        assert data[0]['nodes'][0]['node_id'] == '0001'
        assert data[1]['node_id'] == '0002'

    def test_empty_list(self):
        assert write_node_id([]) == 0


class TestStructureToList:
    def test_dict(self):
        structure = {"title": "A", "nodes": [{"title": "A.1"}]}
        result = structure_to_list(structure)
        assert len(result) == 2
        assert result[0]['title'] == 'A'

    def test_list(self):
        structure = [{"title": "A"}, {"title": "B"}]
        result = structure_to_list(structure)
        assert len(result) == 2

    def test_nested(self):
        structure = {"title": "A", "nodes": [{"title": "A.1", "nodes": [{"title": "A.1.1"}]}]}
        result = structure_to_list(structure)
        assert len(result) == 3


class TestGetLeafNodes:
    def test_no_children(self):
        structure = [{"title": "A", "nodes": []}]
        result = get_leaf_nodes(structure)
        assert len(result) == 1

    def test_with_children(self):
        structure = [{"title": "A", "nodes": [{"title": "A.1", "nodes": []}]}]
        result = get_leaf_nodes(structure)
        assert len(result) == 1
        assert result[0]['title'] == 'A.1'


class TestConvertPhysicalIndexToInt:
    def test_string_with_tags(self):
        assert convert_physical_index_to_int('<physical_index_5>') == 5

    def test_string_without_tags(self):
        assert convert_physical_index_to_int('physical_index_5') == 5

    def test_list(self):
        data = [{'physical_index': '<physical_index_3>'}]
        result = convert_physical_index_to_int(data)
        assert result[0]['physical_index'] == 3

    def test_already_int(self):
        assert convert_physical_index_to_int(5) == 5


class TestConvertPageToInt:
    def test_string_page(self):
        data = [{'page': '5'}]
        result = convert_page_to_int(data)
        assert result[0]['page'] == 5

    def test_int_page(self):
        data = [{'page': 5}]
        result = convert_page_to_int(data)
        assert result[0]['page'] == 5


class TestRemoveFields:
    def test_remove_text(self):
        data = [{'title': 'A', 'text': 'hello', 'nodes': []}]
        result = remove_fields(data, fields=['text'])
        assert 'text' not in result[0]
        assert 'title' in result[0]

    def test_remove_multiple(self):
        data = [{'title': 'A', 'text': 'hello', 'summary': 'sum'}]
        result = remove_fields(data, fields=['text', 'summary'])
        assert 'text' not in result[0]
        assert 'summary' not in result[0]


class TestFormatStructure:
    def test_reorder(self):
        data = [{'text': 'hello', 'title': 'A', 'nodes': []}]
        result = format_structure(data, order=['title', 'nodes'])
        keys = list(result[0].keys())
        assert keys == ['title']

    def test_empty_nodes_removed(self):
        data = [{'title': 'A', 'nodes': []}]
        result = format_structure(data, order=['title', 'nodes'])
        assert 'nodes' not in result[0]


class TestCountTokens:
    def test_empty_text(self):
        assert count_tokens('') == 0

    def test_none_text(self):
        assert count_tokens(None) == 0

    def test_normal_text(self):
        result = count_tokens('hello world')
        assert result > 0
