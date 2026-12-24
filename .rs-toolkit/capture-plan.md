# plain-parser capture plan

Capture target: the whole `plain-parser` project (command line and Python library), commit `d02388a`.
Specs live in `memento/`.

## Composition

```
memento/
  config.yaml
  template/
    plain_language.plain      import module: shared vocabulary (module, section, functionality, concept, spec tree, ...)
    python_stack.plain        import module: Python stack, unit tests, conformance tests, Python names of the operations
  module_structure.plain      1. one spec plain file -> spec tree: frontmatter, sections, functionalities, comments, error location
  concepts.plain              2. concept definitions, concept checks, definition order, cycles
  templates_and_resources.plain  3. Liquid templates and includes, code variables, linked resources
  module_composition.plain    4. imports, required concepts, base chain, exported concepts
  test_plain_files.plain      5. test plain file format, binding to functionalities, completeness check
  spec_tree_queries.plain     6. func-id navigation, specifications of a functionality, linked resource collection and loading
  plain_parser.plain          7. top-level: `check`, `parse`, `--version`, config file, exit codes
  tests/<module>/<func-id>.plain
  resources/                  parse result schema, Python API list
```

Base chain (each module builds on the one above it):

```
module_structure -> concepts -> templates_and_resources -> module_composition
  -> test_plain_files -> spec_tree_queries -> plain_parser (top-level)
```

Every root module imports `plain_language` and `python_stack`.

## Code components -> specs

| Code | Spec |
|---|---|
| `plain_file.py` (sections, functionalities, frontmatter) | `module_structure` |
| `concept_utils.py`, `graph.py` | `concepts` |
| `loaders.py`, `liquid_nodes.py`, link checks in `plain_file.py` | `templates_and_resources` |
| `plain_file.py` (imports, base chain, exports) | `module_composition` |
| `test_plain_file.py`, `project.py` | `test_plain_files` |
| `plain_spec.py`, `loaders.load_linked_resources` | `spec_tree_queries` |
| `cli.py`, `__init__.py`, `exceptions.py` | `plain_parser` |

## Level of detail

- Functional specs state the behaviour and the error kind. They do not state exact error texts.
- Internal modules are tested through the library operations. The top-level module is tested through the command line.
- Behaviour left out is listed in `.rs-toolkit/interfaces.md`.
