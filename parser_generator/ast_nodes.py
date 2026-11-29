"""AST runtime used by every generated parser.

IMPORTANT: this file is copied verbatim into each generated parser, so it must
stay self-contained (standard library only). That is what makes the generated
parsers independent of the generator.
"""
import json


class Node:
    """A generic AST node: a kind, an optional value and ordered children.

    Parent/child links are kept both ways: every child knows its `parent`.
    """

    def __init__(self, kind, children=None, value=None):
        self.kind = kind
        self.value = value
        self.children = []
        self.parent = None
        for child in (children or []):
            self.add_child(child)

    def add_child(self, child):
        if not isinstance(child, Node):
            raise TypeError(
                "AST children must be Node objects, got %r. Check the semantic "
                "action that builds node '%s'." % (child, self.kind))
        child.parent = self
        self.children.append(child)
        return child

    def is_leaf(self):
        return not self.children

    def label(self):
        """Short text used when printing, e.g.  BinOp '+'  or  Number 3."""
        if self.value is None:
            return self.kind
        return "%s %r" % (self.kind, self.value)

    def walk(self):
        """Pre-order traversal (node first, then its children left to right)."""
        yield self
        for child in self.children:
            yield from child.walk()

    def to_dict(self):
        data = {"type": self.kind}
        if self.value is not None:
            data["value"] = self.value
        if self.children:
            data["children"] = [c.to_dict() for c in self.children]
        return data

    def to_json(self, indent=2):
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)

    def pretty(self):
        """Readable indented tree using box-drawing characters."""
        lines = [self.label()]
        self._pretty_children("", lines)
        return "\n".join(lines)

    def _pretty_children(self, prefix, lines):
        for i, child in enumerate(self.children):
            last = i == len(self.children) - 1
            lines.append(prefix + ("└── " if last else "├── ") + child.label())
            child._pretty_children(prefix + ("    " if last else "│   "), lines)

    def to_dot(self):
        """Graphviz DOT text (optional visualisation: `dot -Tpng`)."""
        out = ["digraph AST {", "  node [shape=box];"]
        ids = {}
        for n in self.walk():
            ids[id(n)] = "n%d" % len(ids)
            label = n.label().replace("\\", "\\\\").replace('"', '\\"')
            out.append('  %s [label="%s"];' % (ids[id(n)], label))
        for n in self.walk():
            for c in n.children:
                out.append("  %s -> %s;" % (ids[id(n)], ids[id(c)]))
        out.append("}")
        return "\n".join(out)

    def __repr__(self):
        return "Node(%r, value=%r, children=%d)" % (self.kind, self.value, len(self.children))


def make_node(kind, items):
    """Default semantic action: build Node(kind) from a (nested) list of items.

    None values are dropped and lists are flattened, so epsilon results vanish.
    """
    node = Node(kind)

    def add(item):
        if item is None:
            return
        if isinstance(item, (list, tuple)):
            for sub in item:
                add(sub)
        else:
            node.add_child(item)

    add(items)
    return node
