import pytest

from parser_generator.ast_nodes import Node, make_node


def test_parent_child_links_and_walk():
    leaf = Node("Number", value=1)
    root = Node("Neg", [leaf])
    assert leaf.parent is root and root.parent is None
    assert [n.kind for n in root.walk()] == ["Neg", "Number"]
    assert leaf.is_leaf() and not root.is_leaf()


def test_non_node_child_is_rejected_with_helpful_message():
    with pytest.raises(TypeError) as info:
        Node("Bad", [42])
    assert "semantic action" in str(info.value)


def test_make_node_flattens_and_drops_none():
    tree = make_node("list", [Node("a"), None, [Node("b"), [Node("c")]]])
    assert [c.kind for c in tree.children] == ["a", "b", "c"]


def test_output_formats():
    tree = Node("Add", [Node("Number", value=1), Node("Number", value=2)], value="+")
    assert tree.pretty().splitlines() == ["Add '+'", "├── Number 1", "└── Number 2"]
    assert tree.to_dict() == {"type": "Add", "value": "+", "children": [
        {"type": "Number", "value": 1}, {"type": "Number", "value": 2}]}
    assert '"type": "Add"' in tree.to_json()
    assert "n0 -> n1;" in tree.to_dot() and repr(tree).startswith("Node('Add'")
