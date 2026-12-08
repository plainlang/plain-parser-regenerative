# PyYAML 6.0.3

Each fact has a runnable example with its exact output. Every example passes `python -m doctest template/python/notes/pyyaml.md` with PyYAML 6.0.3 on CPython 3.14.4, checked on 2026-12-04.

```python
>>> import yaml

```

`BaseLoader` resolves no types: every scalar is its text as written, an empty value is the empty string, an empty document is `None`, a repeated key keeps its last value, and a tag is ignored.

```python
>>> print(yaml.load("", Loader=yaml.BaseLoader))
None
>>> yaml.load("a: yes\nb: null\nc: 007\nd:\nlist: [1.10]\na: 2", Loader=yaml.BaseLoader)
{'a': '2', 'b': 'null', 'c': '007', 'd': '', 'list': ['1.10']}
>>> yaml.load("a: !!python/object/apply:os.system ['true']\nitems:\n  - :X:", Loader=yaml.BaseLoader)
{'a': ['true'], 'items': [{':X': ''}]}

```

`yaml.safe_load` resolves YAML 1.1 types. It returns `None` for an empty text, and for a document that is not a mapping that value.

```python
>>> yaml.safe_load("a: yes\nb: off\nc: 1_000\nd: 2026-10-19")
{'a': True, 'b': False, 'c': 1000, 'd': datetime.date(2026, 10, 19)}
>>> yaml.safe_load(""), yaml.safe_load("- a"), yaml.safe_load("false")
(None, ['a'], False)

```

A syntax error raises a `yaml.YAMLError` whose text names the line and column in the text given, with either loader.

```python
>>> for loader in (yaml.BaseLoader, yaml.SafeLoader):
...     try:
...         yaml.load("a: [1\nb: 2", Loader=loader)
...     except yaml.YAMLError as error:
...         print(type(error).__name__, "line 2, column 2" in str(error))
ParserError True
ParserError True

```
