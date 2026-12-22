# python-liquid2 0.4.0

Every example, with its exact output, passes `python -m doctest template/python/notes/liquid2.md` with python-liquid2 0.4.0 on CPython 3.14.4, checked on 2026-12-06.

```python
>>> import os, tempfile
>>> from liquid2 import Environment, FalsyStrictUndefined, FileSystemLoader, DictLoader
>>> from liquid2.exceptions import LiquidSyntaxError
>>> from liquid2.filter import with_context
>>> templates = DictLoader({"t": "x", "a": "A\n{% include \"it's\" %}", "opt": "{% if t %}t{% else %}none{% endif %}"})
>>> env = Environment(loader=templates)
>>> strict = Environment(loader=templates, undefined=FalsyStrictUndefined)
>>> def raised(call, *args, **kwargs):
...     try:
...         call(*args, **kwargs)
...     except Exception as err:
...         return err
>>> first, second = tempfile.mkdtemp(), tempfile.mkdtemp()
>>> files = {"t": "from first", "s": "a\n{% if %}", "f": "{{ 'x' | nosuch }}", "v": "{{ 'x' | sort: 1, 2, 3 }}", "d": "{{ 1 | divided_by: 0 }}", "u": "a\n{{ y }}", "n": "x\ny\n"}
>>> for folder, texts in ((first, files), (second, {"t": "from second"})):
...     for name, text in texts.items():
...         with open(os.path.join(folder, name), "w") as h:
...             _ = h.write(text)
>>> disk = Environment(loader=FileSystemLoader([second, first]), undefined=FalsyStrictUndefined)

```

The built-in `include` writes a template's text as loaded, its final line break kept and no line indented. `FileSystemLoader.get_source(env, name)` gives a `TemplateSource` whose `source` is the file's text and whose `name` is its full path.

```python
>>> disk.from_string("  {% include 'n' %}z").render()
'  x\ny\nz'
>>> got = disk.loader.get_source(disk, "n")
>>> got.source, got.name == os.path.join(first, "n")
('x\ny\n', True)

```

`FileSystemLoader` searches its directories in order; a template's `full_name()` joins the directory it was found in and its name. An included template is parsed when its `include` renders: every error from it, of parsing (syntax, unknown filter, `validate`) or rendering (`divided_by: 0`, undefined variable), comes at render, with its full name as `template_name` and a `token` in its own text. `get_template` raises only the parse errors.

```python
>>> tpl = disk.get_template("t")
>>> tpl.render(), tpl.full_name() == os.path.join(second, "t")
('from second', True)
>>> for name in "sfvdu":
...     err = raised(disk.from_string("{{ 'before' }}{% include '" + name + "' %}").render)
...     print(type(err).__name__, err.template_name == os.path.join(first, name), err.token.source == files[name], err.token.start, type(raised(disk.get_template, name)).__name__)
LiquidSyntaxError True True 2 LiquidSyntaxError
UnknownFilterError True True 9 UnknownFilterError
LiquidTypeError True True 9 LiquidTypeError
LiquidTypeError True True 7 NoneType
UndefinedError True True 5 NoneType

```

A missing template raises `TemplateNotFoundError` when its `include` or `render` runs: `message` is the name as written, quotes and line breaks kept, `template_name` the template holding the tag, `token.start` the name's offset there.

```python
>>> for source in ("{% include 't' %} {% render 'gone\nx' %}", "{% include 'a' %}"):
...     err = raised(env.from_string(source, name="main").render)
...     print(repr(err.message), err.template_name, err.token.start)
'gone\nx' main 29
"it's" a 14

```

A parsed template's `nodes` hold an `IncludeNode` per include and an `OutputNode` per output, each `token.start` an offset into `token.source`, the whole template. An output's `expression` is a `FilteredExpression`, or a `TernaryFilteredExpression` for an inline `if`, its `left` a `FilteredExpression`. A `FilteredExpression`'s `left` is a `Path`, whose `path` lists the names and indexes read, or a literal such as `StringLiteral`; its `filters` each have `name` and an `args` list, a keyword argument there a `KeywordArgument` with `name` and a parsed `value`, passed to the filter as that keyword. `env.tags["__OUTPUT"]`, an `Output` of `liquid2.builtin`, parses every output, included templates' too, and `env.tags["include"]`, an `IncludeTag`, every include; each returns a node of its `node_class`.

```python
>>> env.filters["show"] = lambda value, **kwargs: f"{value} {kwargs}"
>>> p = env.from_string("{% include 't' %}{{ f | show: n: 1 }}{{ a.b[0] }}{{ 's' | append: '-' }}{{ f if t else g }}")
>>> for n in p.nodes:
...     e = getattr(n, "expression", None)
...     print(type(n).__name__, n.token.start, type(e).__name__, getattr(e.left, "path", type(e.left).__name__) if e else None, [(f.name, [type(a).__name__ for a in f.args]) for f in getattr(e, "filters", None) or []])
IncludeNode 0 NoneType None []
OutputNode 17 FilteredExpression ['f'] [('show', ['KeywordArgument'])]
OutputNode 37 FilteredExpression ['a', 'b', 0] []
OutputNode 49 FilteredExpression StringLiteral [('append', ['PositionalArgument'])]
OutputNode 72 TernaryFilteredExpression FilteredExpression []
>>> args = p.nodes[1].expression.filters[0].args
>>> type(args).__name__, args[0].name, type(args[0].value).__name__, p.nodes[2].token.source[:5]
('list', 'n', 'IntegerLiteral', '{% in')
>>> env.from_string("{{ f | show: n: 1 }}").render(f="x")
"x {'n': 1}"
>>> [(type(t).__name__, t.node_class.__name__) for t in (env.tags["__OUTPUT"], env.tags["include"])]
[('Output', 'OutputNode'), ('IncludeTag', 'IncludeNode')]

```

With `FalsyStrictUndefined` an undefined variable raises `UndefinedError` at render, with `message`, `token` and `template_name`; the message names what was read up to the missing part, or says `index out of range`. Alone as an `if`, `elsif` or `unless` condition it is false, in `for` it fails, and `assign` and an include argument take it.

```python
>>> errors = [raised(strict.from_string(src).render, a={}, l=[]) for src in ("a {{ x }}", "{{ a.b.c }}", "{{ l[0] }}", "{% for i in x %}{% endfor %}")]
>>> {type(e).__name__ for e in errors}, [e.message for e in errors]
({'UndefinedError'}, ["'x' is undefined", 'a.b is undefined', 'index out of range', "'x' is undefined"])
>>> strict.from_string("{% if x %}y{% elsif x %}e{% else %}n{% endif %}{% unless x %}u{% endunless %}{% assign z = x %}{% include 'opt', t: x %}").render()
'nunone'

```

A filter's `validate`, on a function too, is called once per use as `from_string` parses, even in a branch that never runs, with the environment, the token, the filter's name and the arguments as parsed nodes; what it raises, such as the built-in `sort`'s `LiquidTypeError`, comes out of `from_string`.

```python
>>> shout = lambda value, *args, **kwargs: value
>>> shout.validate = lambda env, token, name, args: print(name, [type(a.value).__name__ for a in args])
>>> env.filters["shout"] = shout
>>> _ = env.from_string("{{ f | shout: 'a', c, k: 1 }}{% if false %}{{ f | shout }}{% endif %}")
shout ['StringLiteral', 'Path', 'IntegerLiteral']
shout []
>>> type(raised(env.from_string, "{% if false %}{{ x | sort: 1, 2, 3 }}{% endif %}")).__name__
'LiquidTypeError'

```

`from_string` raises a syntax error before anything renders, with `template_name`, `message` and `token`; `token.start` is an offset into `token.source`, the whole template, not the tag. An unknown filter raises `UnknownFilterError` there too, even in a branch that never runs; it is no `LiquidSyntaxError`.

```python
>>> for source in ("a\nb {% if %}", "a\n{% if false %}{{ 'x' | nosuch }}{% endif %}"):
...     err = raised(strict.from_string, source, name="main")
...     print(type(err).__name__, isinstance(err, LiquidSyntaxError), err.template_name, repr(err.message), err.token.start, err.token.source == source)
LiquidSyntaxError True main 'missing expression' 4 True
UnknownFilterError False main "unknown filter 'nosuch'" 25 True

```

`to_liquid_string` of `liquid2.stringify` gives a value as Liquid prints it.

```python
>>> from liquid2.stringify import to_liquid_string
>>> [to_liquid_string(value) for value in ("a", 3, True, None, [1, "b"])]
['a', '3', 'true', '', '1b']

```

An output left open at the end, as in `{{ x` or `{{ x |`, has `token.start` equal to the template's length; its `message` reads fine, its `str()`, `detailed_message()` and `context()` raise `ValueError`. A missing end tag has `token.start` -1 and an empty `token.source`.

```python
>>> for source in ("a\n{{ x", "a\n{{ x |", "a\n{% if x %}b"):
...     err = raised(strict.from_string, source, name="main")
...     print(repr(err.message), err.token.start, len(source), repr(err.token.source[:1]))
...     print(type(raised(str, err)).__name__, type(raised(err.detailed_message)).__name__, type(raised(err.context)).__name__)
"unexpected ''" 6 6 'a'
ValueError ValueError ValueError
"unexpected ''" 8 8 'a'
ValueError ValueError ValueError
"expected tag 'endif', found EOI" -1 13 ''
NoneType NoneType NoneType

```

After a comment, `{% # %}`, `{# #}` or a `comment` block, the next token's `start` is stale: the comment's own start, or a place inside the block; its `stop` and `text` are right. The text inside `raw` is a `RawNode` that `env.tags["__RAW"]`, a `RawTag`, parses, not a `ContentNode`.

```python
>>> for source in ("a\n{% # note %}\nb", "a\n{% comment %}x{% endcomment %}\nb", "a\n{% raw %}\nb\n{% endraw %}"):
...     print([(type(node).__name__, node.token.start, node.token.stop, getattr(node, "text", None)) for node in env.from_string(source).nodes])
[('ContentNode', 0, 2, 'a\n'), ('CommentNode', 2, 14, ' note '), ('ContentNode', 2, 16, '\nb')]
[('ContentNode', 0, 2, 'a\n'), ('CommentNode', 2, 32, 'x'), ('ContentNode', 15, 34, '\nb')]
[('ContentNode', 0, 2, 'a\n'), ('RawNode', 2, 26, '\nb\n')]
>>> type(env.tags["__RAW"]).__name__
'RawTag'

```

A filter decorated with `liquid2.filter.with_context` gets a `context` keyword argument after the input and its arguments; without the decorator a keyword-only `context` is never passed.

```python
>>> env.filters.update(kept=with_context(lambda value, *args, context: value), bare=lambda value, *args, context: value)
>>> env.from_string("{{ 'a' | kept: '-' }}").render(), type(raised(env.from_string("{{ 'a' | bare }}").render)).__name__
('a', 'LiquidTypeError')

```

With `FalsyStrictUndefined`, `plus`, `times`, `minus` and `split` default an undefined argument, `divided_by`, `modulo`, `slice` and `truncate` raise `LiquidTypeError`, as `date` does on an undefined input, and `append`, `prepend`, `remove` and `replace` raise `UndefinedError`.

```python
>>> def outcome(source):
...     err = raised(strict.from_string("{{ " + source + " }}").render)
...     return type(err).__name__ if err else strict.from_string("{{ " + source + " }}").render()
>>> [outcome(f"3 | {name}: x") for name in ("plus", "times", "minus")], outcome("'a,b' | split: x | join: '+'")
(['3', '0', '3'], 'a+,+b')
>>> {outcome(f"'a' | {name}: x") for name in ("divided_by", "modulo", "slice", "truncate")}, outcome("x | date: '%Y'")
({'LiquidTypeError'}, 'LiquidTypeError')
>>> {outcome(f"'a' | {name}") for name in ("append: x", "prepend: x", "remove: x", "replace: x, 'b'")}
{'UndefinedError'}

```
