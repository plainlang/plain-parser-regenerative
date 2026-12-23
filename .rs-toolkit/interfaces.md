# plain-parser interfaces

Captured from commit `d02388a`. Two interfaces: the command line and the Python library.
Outcomes are given at behaviour level. Exact message texts are not part of the contract unless quoted.

## 1. Command line

```
plain-parser check <file.plain> [--template-dir DIR] [--tests-folder DIR]... [--config-name NAME]
plain-parser parse <file.plain> [--template-dir DIR] [--tests-folder DIR]... [--config-name NAME]
plain-parser --version
```

### Exit codes

| Code | Meaning |
|---|---|
| 0 | Success |
| 1 | The module, its base chain, a test plain file, or a linked resource is invalid |
| 2 | Usage error (bad arguments, ambiguous or unreadable config file, conformance tests on without a tests folder) |
| 130 | Interrupted |

### `--version`

- stdout: `plain-parser <version>`. Exit 0.

### `check`

- Success: stdout `<file as given>: OK`, stderr empty, exit 0.
- Invalid input: stdout empty, stderr `Error: <message>`, exit 1. The message names the module or file, and the line where known.
- Reads every linked file of every module in the chain and of the scenarios:
  - text file: must be UTF-8 and hold no large base64 blob (8192 or more base64 characters in one run);
  - `.png`, `.jpg`, `.jpeg` (any letter case): at most 3.5 MiB, content must start with the signature of its type;
  - `.svg`: rejected;
  - any other binary file: rejected.
- Stops at the first error.

### `parse`

- Success: stdout is one UTF-8 JSON document and nothing else, exit 0.
  - `format_version`: 2
  - `modules`: list of `{"module": <name>, "tree": <spec tree>}`, deepest ancestor first, entry module last.
  - `resources`: link target as written -> path of the matched file relative to the entry module's directory, `/` as separator.
  - `test_plain_files`: path of each bound test plain file relative to the entry module's directory -> `{"module", "func_id"}`.
- Parser error: stdout is `{"format_version": 2, "type": <error kind>, "message": <text>}`, stderr empty, exit 1. The message is the same text `check` prints after `Error: `.
- Linked files are located but not read: a binary linked file that `check` rejects is accepted.

### Options and config file

- Modules, included templates and linked resources are looked up in the entry file's directory first, then in the template directory.
- Template directory: `--template-dir`, else the `template-dir` (or `template_dir`) key of the config file. A directory that does not exist is ignored.
- Tests folders: `--tests-folder` (repeatable), else the `tests-folder` (or `tests_folder`) key of the config file (one value or a list). Without both, no test plain files are read. A folder that does not exist is skipped.
- Config file: `config.yaml`, or the name given with `--config-name`. Looked up next to the entry file and in the working directory. Found in both (two different files): usage error. Not readable as YAML: usage error. Relative paths in it resolve against the config file's directory. Options win over config values. Other keys are ignored.
- `conformance-tests-script` (or `conformance_tests_script`) set in the config file: every functionality of every module in the chain needs a test plain file bound to it; a missing one is an error (exit 1). With no tests folder at all it is a usage error (exit 2).

### Spec tree (per module)

- `definitions`, `implementation reqs`, `test reqs`: lists of `{"markdown", "linked_resources"?, "code_variables"?}`, one entry per top-level `- ` item. A section the module does not have, own or imported, is absent.
- `functional specs`: list of `{"id", "markdown", "linked_resources", "conformance_tests", "acceptance_tests", "code_variables"?}`, one per `# <func-id>` heading, in file order.
- Scenario entry: `{"id", "text", "linked_resources", "code_variables"?}`, text as written.
- `linked_resources` entry: `{"text", "target"}`.
- In `markdown`, a link `[text](target)` is shown as `` `[resource]text` ``.
- `definitions` are ordered so that a concept comes after the concepts its definition references.

## 2. Python library (`plain_parser`)

### Entry points

| Name | Input | Result |
|---|---|---|
| `plain_file_parser(file_name, template_dirs)` | entry file name, search directories | `(module_name, tree, base_modules)`; validates the module and its whole base chain |
| `parse_module_chain(file_name, template_dirs)` | same | list of `(module_name, tree)`, deepest ancestor first, entry last, each module once |
| `project.parse_project(file_name, template_dirs, tests_folders, require_test_plain_files)` | adds tests folders | `.chain` as above with scenarios merged in; `.test_plain_files` (each with `path`, `name`, `parsed.module`, `parsed.func_id`) |
| `plain_file.read_module_plain_source(module_name, template_dirs)` | | module text |
| `get_filename_from_module_name`, `get_module_name_from_filename` | | `<name>.plain` and back |
| `test_plain_file.parse_test_plain_file_source(text, name, template_dirs, code_variables)` | | module, func_id, conformance and acceptance scenarios |
| `test_plain_file.is_test_plain_file(metadata)` | frontmatter keys | whether both `module` and `func_id` are present |

### Tree helpers (`plain_parser.plain_spec`)

- Section names: `DEFINITIONS`, `NON_FUNCTIONAL_REQUIREMENTS`, `TEST_REQUIREMENTS`, `FUNCTIONAL_REQUIREMENTS`, `CONFORMANCE_TESTS`, `ACCEPTANCE_TESTS`.
- `is_semantic_id(text)`.
- `get_frids`, `get_first_frid`, `get_next_frid`, `get_previous_frid`, `get_frids_before`, `get_frids_range(tree, start, end=None)`.
- `has_acceptance_tests(tree)`.
- `get_specifications_for_frid(tree, frid, replace_code_variables=True)` -> `(specifications, code_variables or None)`.
- `collect_linked_resources(tree, linked_resources_list, specifications_list, include_test_scenarios, frid=None)`.
- `hash_text(text)`, `get_hash_value(specifications)`: SHA-256 hex digests.

### Other

- `loaders.load_linked_resources(template_dirs, resources_list, module_name)` -> target -> text, or `LinkedImage(mime_type, data)`.
- `loaders.find_large_base64_blob(text)`, `loaders.MAX_BASE64_BLOB_LENGTH` (8192).
- `loaders.resolve_linked_resource`, `loaders.find_resource_dir`, `loaders.relative_resource_path`.
- `concept_utils.DEFAULT_CONCEPTS`, `extract_concepts_from_definition`, `validate_concepts`, `sort_definitions`.

### Error kinds (`plain_parser.exceptions`)

| Kind | When |
|---|---|
| `PlainSyntaxError` | Any structural, frontmatter, concept, link, Liquid syntax, or test plain file error |
| `ModuleDoesNotExistError` | A module file is not found in the search directories |
| `MissingFunctionalitiesError` | The entry module or a base module has no functional specs section |
| `ImportedModuleWithFunctionalitiesError` | An imported module has a functional specs section |
| `MissingTestPlainFileError` | Test plain files are required and a functionality has none |
| `UnsupportedBase64Content` | A module, test plain file or linked text file holds a large base64 blob |
| `UnsupportedResourceType` | A linked file is binary and not a PNG or JPEG image |
| `UnsupportedImage` (a kind of `UnsupportedResourceType`) | A linked image is SVG, too large, or its content does not match its extension |
| `InvalidFridArgument` | `get_frids_range` gets an unknown or reversed func-id |
| `InvalidLiquidVariableName` | A template variable holds a prohibited character |

Other failures (unknown func-id in a tree helper, a missing linked file at load time, an undefined Liquid variable, one code variable with two values) raise an error without a dedicated kind.

## Left out on purpose

- Exact wording of error messages.
- The order in which errors of different modules in a chain are reported.
- Output edge cases of `parse`: closed pipe, stdout without a byte stream, file names that are not valid UTF-8, a result that JSON cannot hold.
- The cycle search helper (`plain_parser.graph`) and the limit of 10 reported cycles.
- Internal helpers: `parse_plain_source`, `parse_plain_file`, `marshall_plain_source`, `liquid_nodes`, `PlainFileParseResult`.
