import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from papermind.page_index_md import (
    extract_nodes_from_markdown, extract_node_text_content,
    build_tree_from_nodes, clean_tree_for_output
)


class TestExtractNodesFromMarkdown:
    def test_single_header(self):
        md = "# Title\n\nSome content"
        nodes, lines = extract_nodes_from_markdown(md)
        assert len(nodes) == 1
        assert nodes[0]['node_title'] == 'Title'

    def test_multiple_headers(self):
        md = "# Title\n\nContent\n\n## Subtitle\n\nMore content"
        nodes, lines = extract_nodes_from_markdown(md)
        assert len(nodes) == 2
        assert nodes[0]['node_title'] == 'Title'
        assert nodes[1]['node_title'] == 'Subtitle'

    def test_code_block_ignored(self):
        md = "# Title\n\n```\n# Not a header\n```\n\n## Real Header"
        nodes, lines = extract_nodes_from_markdown(md)
        assert len(nodes) == 2
        assert nodes[1]['node_title'] == 'Real Header'

    def test_empty_content(self):
        md = ""
        nodes, lines = extract_nodes_from_markdown(md)
        assert len(nodes) == 0

    def test_no_headers(self):
        md = "Just some text\nNo headers here"
        nodes, lines = extract_nodes_from_markdown(md)
        assert len(nodes) == 0


class TestExtractNodeTextContent:
    def test_basic(self):
        node_list = [
            {'node_title': 'Title', 'line_num': 1},
            {'node_title': 'Sub', 'line_num': 2}
        ]
        lines = ['# Title', '## Sub']
        result = extract_node_text_content(node_list, lines)
        assert len(result) == 2
        assert result[0]['title'] == 'Title'
        assert result[0]['level'] == 1
        assert result[1]['level'] == 2

    def test_text_extraction(self):
        node_list = [
            {'node_title': 'A', 'line_num': 1},
            {'node_title': 'B', 'line_num': 3}
        ]
        lines = ['# A', 'text A', '## B', 'text B']
        result = extract_node_text_content(node_list, lines)
        assert 'text A' in result[0]['text']
        assert 'text B' in result[1]['text']


class TestBuildTreeFromNodes:
    def test_flat(self):
        nodes = [
            {'title': 'A', 'level': 1, 'text': 'a', 'line_num': 1},
            {'title': 'B', 'level': 1, 'text': 'b', 'line_num': 3}
        ]
        tree = build_tree_from_nodes(nodes)
        assert len(tree) == 2
        assert tree[0]['title'] == 'A'

    def test_nested(self):
        nodes = [
            {'title': 'A', 'level': 1, 'text': 'a', 'line_num': 1},
            {'title': 'A.1', 'level': 2, 'text': 'a1', 'line_num': 3},
            {'title': 'B', 'level': 1, 'text': 'b', 'line_num': 5}
        ]
        tree = build_tree_from_nodes(nodes)
        assert len(tree) == 2
        assert len(tree[0]['nodes']) == 1
        assert tree[0]['nodes'][0]['title'] == 'A.1'

    def test_deep_nesting(self):
        nodes = [
            {'title': 'L1', 'level': 1, 'text': '', 'line_num': 1},
            {'title': 'L2', 'level': 2, 'text': '', 'line_num': 2},
            {'title': 'L3', 'level': 3, 'text': '', 'line_num': 3},
        ]
        tree = build_tree_from_nodes(nodes)
        assert len(tree) == 1
        assert len(tree[0]['nodes']) == 1
        assert len(tree[0]['nodes'][0]['nodes']) == 1

    def test_empty(self):
        assert build_tree_from_nodes([]) == []


class TestCleanTreeForOutput:
    def test_keeps_specific_fields(self):
        tree = [{'title': 'A', 'node_id': '0001', 'text': 'hello', 'line_num': 1, 'nodes': [], 'extra': 'removed'}]
        result = clean_tree_for_output(tree)
        assert 'title' in result[0]
        assert 'node_id' in result[0]
        assert 'text' in result[0]
        assert 'line_num' in result[0]
        assert 'extra' not in result[0]

    def test_nested_clean(self):
        tree = [{
            'title': 'A', 'node_id': '0001', 'text': 'hello', 'line_num': 1, 'nodes': [],
            'extra': 'x',
            'nodes': [{'title': 'A.1', 'node_id': '0002', 'text': 'world', 'line_num': 3, 'nodes': [], 'extra': 'y'}]
        }]
        result = clean_tree_for_output(tree)
        assert 'extra' not in result[0]
        assert 'extra' not in result[0]['nodes'][0]
