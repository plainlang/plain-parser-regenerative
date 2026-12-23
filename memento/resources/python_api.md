# Python API of `plain_parser`

Names not listed here are internal.

## Parse operations

| Operation | Python name | Result |
|---|---|---|
| ParseModule | `plain_parser.plain_file_parser(plain_source_file_name, template_dirs)`, also `plain_parser.plain_file.plain_file_parser` | tuple `(module_name, spec_tree, base_modules)` |
| ParseChain | `plain_parser.parse_module_chain(plain_file_name, template_dirs)`, also `plain_parser.plain_file.parse_module_chain` | list of `(module_name, spec_tree)` tuples |
| ParseProject | `plain_parser.project.parse_project(plain_file_name, template_dirs, tests_folders, require_test_plain_files)` | object with `chain` (as ParseChain) and `test_plain_files` |
| ParseTestFile | `plain_parser.test_plain_file.parse_test_plain_file_source(plain_source_text, name, template_dirs, code_variables)` | object with `module`, `func_id`, `conformance_tests`, `acceptance_tests`; each scenario has `id`, `text`, `linked_resources` and `to_dict()` |
| Read a module's text | `plain_parser.plain_file.read_module_plain_source(module_name, template_dirs)` | `str` |
| Module name <-> file name | `plain_parser.get_filename_from_module_name(module_name)`, `plain_parser.get_module_name_from_filename(filename)` | `str` |

- `template_dirs` is the search directory list (`list[str]`). Its first entry is the entry module's directory.
- `tests_folders` is a `list[str]` of paths. A relative path is relative to the working directory.
- `code_variables` of `parse_test_plain_file_source` is a `dict` that the call can fill; pass `{}`.
- A spec tree is a `dict` with the keys of `spec_tree.schema.json`.
- An entry of `test_plain_files` has `path` (file on disk), `name` (path relative to the entry module's directory, `/` as separator) and `parsed` (the parsed test plain file).
- `plain_parser.plain_file.PLAIN_SOURCE_FILE_EXTENSION` is `".plain"`.

## Spec tree queries: `plain_parser.plain_spec`

| Operation | Python name | Result |
|---|---|---|
| `func-ids` | `get_frids(plain_source_tree)` | iterator of func-ids |
| `first-func-id` | `get_first_frid(plain_source_tree)` | func-id or `None` |
| `next-func-id` | `get_next_frid(plain_source_tree, frid)` | func-id or `None` |
| `previous-func-id` | `get_previous_frid(plain_source_tree, frid)` | func-id or `None` |
| `func-ids-before` | `get_frids_before(plain_source_tree, target_frid)` | `list[str]` |
| `func-id-range` | `get_frids_range(plain_source, start, end=None)` | `list[str]` |
| `is-func-id` | `is_semantic_id(text)` | `bool` |
| `has-acceptance-tests` | `has_acceptance_tests(plain_source_tree)` | `bool` |
| `specifications-for` | `get_specifications_for_frid(plain_source_tree, frid, replace_code_variables=True)` | tuple `(specifications, code_variables)`; `specifications` is a `dict`, `code_variables` is a `dict` name -> value, or `None` |
| `collect-linked-resources` | `collect_linked_resources(plain_source_tree, linked_resources_list, specifications_list, include_test_scenarios, frid=None)` | appends to `linked_resources_list` and sorts it; returns `bool`. `specifications_list` is a list of section names, or `None` for all sections |
| `hash-text` | `hash_text(text)` | hex `str` |
| `hash-value` | `get_hash_value(specifications)` | `hash_text(json.dumps(specifications, indent=4))` |

Constants: `DEFINITIONS`, `NON_FUNCTIONAL_REQUIREMENTS`, `TEST_REQUIREMENTS`, `FUNCTIONAL_REQUIREMENTS` are `"definitions"`,
`"implementation reqs"`, `"test reqs"`, `"functional specs"`. `CONFORMANCE_TESTS`, `ACCEPTANCE_TESTS` are
`"conformance_tests"`, `"acceptance_tests"`.

A query that fails without a dedicated error kind raises another exception.

## Linked files: `plain_parser.loaders`

| Python name | Result |
|---|---|
| `load_linked_resources(template_dirs, resources_list, module_name)` (LoadLinkedFiles) | `dict` target -> `str` (text file) or `LinkedImage` |
| `LinkedImage` | object with `mime_type: str` and `data: bytes` |
| `resolve_linked_resource(dirs, file_name)` | path of the first matching file, or `None` |
| `find_large_base64_blob(text)` | the blob, or `None` |
| `MAX_BASE64_BLOB_LENGTH` | `8192` |

## Concepts: `plain_parser.concept_utils`

| Python name | Result |
|---|---|
| `DEFAULT_CONCEPTS` | `set` of the predefined concept tokens |

## Error kinds: `plain_parser.exceptions`

Each error kind is an exception class with the same name: `PlainSyntaxError`, `ModuleDoesNotExistError`,
`MissingFunctionalitiesError`, `ImportedModuleWithFunctionalitiesError`, `MissingTestPlainFileError`,
`UnsupportedBase64Content`, `UnsupportedResourceType`, `UnsupportedImage` (a subclass of `UnsupportedResourceType`),
`InvalidFridArgument`, `InvalidLiquidVariableName`.

A failure without a dedicated error kind raises another exception.

## Command line

- The console command `plain-parser` runs `plain_parser.cli.main`.
- `plain_parser.cli.main(argv=None)` returns the exit code as `int`. For a usage error and for `--version` it raises `SystemExit` with the exit code.
