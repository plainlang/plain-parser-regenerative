# mistletoe 1.6.0

Examples pass `python -m doctest` on mistletoe 1.6.0.

```python
>>> import io, mistletoe
>>> from mistletoe.markdown_renderer import MarkdownRenderer
>>> from mistletoe.block_token import Heading, SetextHeading
>>> from mistletoe.span_token import Link
>>> from mistletoe.utils import traverse
>>> def parse(text):
...     with MarkdownRenderer():
...         return mistletoe.Document(io.StringIO(text))
>>> def blocks(text):
...     return [(type(b).__name__, b.line_number) for b in parse(text).children]
>>> def inside(text, *path):
...     block = parse(text)
...     for i in path:
...         block = block.children[i]
...     return [(type(c).__name__, c.line_number) for c in block.children]
>>> def links(text):
...     return [found.node for found in traverse(parse(text), klass=Link)]
>>> def kinds(text):
...     return [type(child).__name__ for child in links(text)[0].children]

```

## Blocks

The examples parse with a `MarkdownRenderer` active. `mistletoe.Document` sets `line_number` on each block, counted from 1 in the text given.

```python
>>> blocks("a\n\n# b\n")
[('Paragraph', 1), ('BlankLine', 2), ('Heading', 3)]

```

A `Document`'s tokens depend on the renderer active while it parses. With a `MarkdownRenderer`, a blank line is a `BlankLine` block, a link reference definition a `LinkReferenceDefinitionBlock`, an HTML block an `HtmlBlock` holding one `RawText`, which ends a quote as CommonMark says, and inline HTML an `HtmlSpan`.

```python
>>> sample = "<div>\nx\n</div>\n\n[r]: x.md\n\npara <b>y</b>\n"
>>> [type(b).__name__ for b in parse(sample).children], [type(c).__name__ for c in parse(sample).children[-1].children]
(['HtmlBlock', 'BlankLine', 'LinkReferenceDefinitionBlock', 'BlankLine', 'Paragraph'], ['RawText', 'HtmlSpan', 'RawText', 'HtmlSpan'])
>>> [type(c).__name__ for c in parse(sample).children[0].children], blocks("> a\n<div>\n")
(['RawText'], [('Quote', 1), ('HtmlBlock', 2)])

```

## Writing

`MarkdownRenderer().render(token)` writes a block token back as markdown, each line ended by `\n`: a `ListItem` with its marker and a `Link` as written. `render_link` writes a `Link` and gives `Fragment` objects with a `.text`.

```python
>>> found = parse('- [a](x.md "T")\n\n  b\n').children[0].children[0]
>>> with MarkdownRenderer() as renderer:
...     link = found.children[0].children[0]
...     renderer.render(found), [part.text for part in renderer.render_link(link)][-4:]
('- [a](x.md "T")\n\n  b\n', ['"', 'T', '"', ')'])

```

A block quote is a `Quote` with only its start line. A lazy continuation line joins it with no token of its own, and a blank line ends it. A heading or a bullet item with text under a quote starts a block of its own, while an ordered item not numbered 1 and a bare `-` are lazy lines, as CommonMark says.

```python
>>> blocks("> a\nb\n"), blocks("> a\n\nb\n")
([('Quote', 1)], [('Quote', 1), ('BlankLine', 2), ('Paragraph', 3)])
>>> blocks("> c\n# h\n"), blocks("> c\n- x\n"), blocks("> c\n2. x\n"), blocks("> c\n-\n")
([('Quote', 1), ('Heading', 2)], [('Quote', 1), ('List', 2)], [('Quote', 1)], [('Quote', 1)])

```

A quote on a list item's marker line starts on that line, and a `>` line inside a fence in a list item is code.

```python
>>> inside("- > A note.\n", 0, 0), inside("- a\n  ```\n  > code\n  ```\n", 0, 0)
([('Quote', 1)], [('Paragraph', 1), ('CodeFence', 2)])

```

A setext heading is a `SetextHeading`, not a `Heading`.

```python
>>> blocks("A\n===\n\n# B\n"), issubclass(SetextHeading, Heading)
([('SetextHeading', 1), ('BlankLine', 3), ('Heading', 4)], False)

```

`***name***` parses as `Paragraph` → `Emphasis` → `Strong` → `RawText`, one child at each level, and `___name___` to the same shape. `.delimiter` holds the delimiter character.

```python
>>> def shape(text):
...     token, found = parse(text).children[0], []
...     while getattr(token, "children", None):
...         found.append((type(token).__name__, len(token.children), getattr(token, "delimiter", None)))
...         token = token.children[0]
...     return found, token.content
>>> shape("***name***\n"), shape("___name___\n")[0][1:], shape("*__name__*\n")[0][1:]
(([('Paragraph', 1, None), ('Emphasis', 1, '*'), ('Strong', 1, '*')], 'name'), [('Emphasis', 1, '_'), ('Strong', 1, '_')], [('Emphasis', 1, '*'), ('Strong', 1, '_')])

```

## Text

The plain characters of a paragraph are `RawText` tokens, an entity reference decoded, and a line break a `LineBreak` whose `content` holds the spaces before it.

```python
>>> [(type(child).__name__, child.content) for child in parse("one  \ntwo\nx &amp; z\n").children[0].children]
[('RawText', 'one'), ('LineBreak', '  '), ('RawText', 'two'), ('LineBreak', ''), ('RawText', 'x & z')]

```

A `Heading`'s `content` is a class attribute left by the last heading read, while its text is in its children.

```python
>>> found = parse("# first\n\n# second\n").children[::2]
>>> [heading.content for heading in found], [heading.children[0].content for heading in found], "content" in vars(found[0])
(['second', 'second'], ['first', 'second'], False)

```

A `# text` line is a `Heading` with `.level`. Its closing run of `#` is not part of its text, and a code span or emphasis in it holds its text in a `RawText` child.

```python
>>> [(type(c).__name__, getattr(c, "content", None) or c.children[0].content) for text in ("# a #\n", "# `a-b`\n", "# *a*\n") for c in parse(text).children[0].children], parse("## a #\n").children[0].level
([('RawText', 'a'), ('InlineCode', 'a-b'), ('Emphasis', 'a')], 2)

```

## Links

An inline link `[text](target "title")` and a reference-style link `[text][ref]` with its `[ref]: target` definition are both a `span_token.Link`, with `.target` the destination (angle brackets removed) and `.children` the span tokens of the text. Its `dest_type` is `uri` or `angle_uri` for an inline link and `full`, `collapsed` or `shortcut` for a reference-style one. An image is an `Image`, an autolink an `AutoLink`, and a link inside a code span or a fenced code block is text, so none of them is a `Link`.

```python
>>> [(found.target, found.dest_type) for found in links('[a](<x y.md> "T") [b][r] [r][] [r]\n\n[r]: z.md\n')]
[('x y.md', 'angle_uri'), ('z.md', 'full'), ('z.md', 'collapsed'), ('z.md', 'shortcut')]
>>> [type(child).__name__ for child in parse("![i](i.png) <https://a.b> `[c](c.md)` [l](l.md)\n").children[0].children]
['Image', 'RawText', 'AutoLink', 'RawText', 'InlineCode', 'RawText', 'Link']
>>> links("```\n[a](b.md)\n```\n")
[]

```

A link's text is its children: plain characters a `RawText` with `.content`, a backslash escape an `EscapeSequence`, a line break a `LineBreak`, and a code span, emphasis or strong emphasis an `InlineCode`, `Emphasis` or `Strong`, which have no `.content`. An entity reference is decoded into the `RawText`, and an empty text has no child.

```python
>>> kinds("[a\\_b](x)"), kinds("[a\nb](x)"), kinds("[](x)"), links("[a &amp; b](x)")[0].children[0].content
(['RawText', 'EscapeSequence', 'RawText'], ['RawText', 'LineBreak', 'RawText'], [], 'a & b')
>>> [(type(child).__name__, getattr(child, "content", None)) for child in links("[a *b* **c** `d`](x)")[0].children]
[('RawText', 'a '), ('Emphasis', None), ('RawText', ' '), ('Strong', None), ('RawText', ' '), ('InlineCode', None)]

```

`.children` lists a token's children in source order. `traverse(token, klass=Link)` of `mistletoe.utils` walks breadth-first: a link in emphasis comes after a top-level link of the same paragraph.

```python
>>> nested = "a *b [x](x.md)* [y](y.md)\n"
>>> [type(child).__name__ for child in parse(nested).children[0].children], [found.target for found in links(nested)]
(['RawText', 'Emphasis', 'RawText', 'Link'], ['y.md', 'x.md'])

```

## More

A span token has no position, and links written differently can be equal: spaces around the target, a line break before it and an escape in it leave no trace.

```python
>>> def written(text):
...     found = links(text)[0]
...     return found.target, [child.content for child in found.children]
>>> written("[a](x.md)") == written("[a]( x.md )") == written("[a](\nx.md)"), written("[a](x\\_y.md)"), hasattr(links("[a](x.md)")[0], "line_number")
(True, ('x_y.md', ['a']), False)

```

mistletoe departs from CommonMark in two places: a line after a fence opened in a quote joins the fence, and a paragraph after a heading in a quote joins the quote. CommonMark ends the quote before each.

```python
>>> inside("> ```\n> code\ntext\n", 0), inside("> # h\ntext\n", 0)
([('CodeFence', 1)], [('Heading', 1), ('Paragraph', 2)])

```

A `Document` also accepts any iterable of lines, and its `.children` is a plain `list`.

```python
>>> [type(child).__name__ for child in mistletoe.Document(["# a\n", "\n", "b\n"]).children], type(parse("a\n").children).__name__
(['Heading', 'Paragraph'], 'list')

```

Every list is a `List` of `ListItem` tokens. Code blocks are `BlockCode` (indented) or `CodeFence`, a thematic break a `ThematicBreak` with no `RawText` descendant, and a table a `Table` whose `children` are its body rows and whose header is `.header`.

```python
>>> [(type(b).__name__, [type(c).__name__ for c in b.children]) for b in parse("- a\n- b\n\n1. a\n").children]
[('List', ['ListItem', 'ListItem']), ('List', ['ListItem'])]
>>> found = parse("```\nc\n```\n\n    code\n\n---\n\n| h |\n|---|\n| r |\n| s |\n").children[::2]
>>> [type(block).__name__ for block in found], list(traverse(found[2])), type(found[3].header).__name__, len(found[3].children)
(['CodeFence', 'BlockCode', 'ThematicBreak', 'Table'], [], 'TableRow', 2)

```

Tokens parsed with no renderer active are written without the blank lines inside a list item.

```python
>>> bare = mistletoe.Document(io.StringIO("- a\n\n  b\n"))
>>> with MarkdownRenderer() as renderer:
...     renderer.render(bare.children[0].children[0])
'- a\n  b\n'

```
