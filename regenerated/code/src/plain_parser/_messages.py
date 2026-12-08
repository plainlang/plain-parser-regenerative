"""The only module holding error message text."""

from typing import Any

MESSAGES: dict[str, str] = {
    "circular-definitions": "{header}{cycle_lines}",
    "concept-defined-twice": "Syntax error: Concepts were defined multiple times: {concept_list} .",
    "required-concept-not-defined": "Plain syntax error: Not all required concepts were defined. Missing required concepts: {concept_list}.",
    "base64-data-in-plain-file": "Plain file '{file}' contains a base64-encoded blob ({length} characters). This is not supported. Remove the base64 data from the file.",
    "file-extension-not-plain": "Plain syntax error: Invalid plain file extension: {suffix}. Expected: .plain.",
    "module-not-found": "Module does not exist ({module}).",
    "circular-import": "Plain syntax error: Circular import detected: {module}.",
    "circular-requires": "Plain syntax error: Circular required module detected: {module}.",
    "required-modules-not-in-one-line": "Plain syntax error: There must be a fixed order how required modules are dependent ({module}).",
    "imported-module-with-functional-specs": "Module '{module}' is imported but contains functional specs. Imported modules may only provide definitions, implementation reqs, and test reqs — use 'requires' instead of 'import' if this module's functionalities should be built on.",
    "predefined-concept-exported": "Plain syntax error: Module '{module}' cannot export default concept {concept}. Only user-defined concepts can be exported.",
    "undefined-concept-exported": "Plain syntax error: Module '{module}' exports undefined concept {concept}. An exported concept must be defined in this module's definitions or in an imported module; a concept inherited through requires cannot be re-exported.",
    "missing-implementation-reqs": "Plain syntax error: Module '{module}' defines functionalities but specifies no implementation reqs. At least one implementation req is required. Implementation reqs are not inherited through 'requires' — add them to this module, or 'import' a module that provides them.",
    "missing-functional-specs": "Module '{module}' does not have any functionality specified. At least one functionality is required for rendering.",
    "file-not-utf8": "Plain syntax error: File '{file}' is not UTF-8 text.",
    "frontmatter-not-yaml": "Plain syntax error: Invalid frontmatter: {yaml_error}",
    "frontmatter-not-mapping": "Plain syntax error: Invalid frontmatter: expected a mapping of keys to values.",
    "frontmatter-value-not-list": "Syntax error: Invalid {directive} metadata. Expected a list.",
    "import-or-requires-item-not-module-name": "Plain syntax error: Invalid {directive} metadata. Each entry must be a module name.",
    "concept-list-item-not-text-or-mapping": "Plain syntax error: Invalid {directive} metadata. Expected a dictionary or a string.",
    "template-not-utf8": "{decode_error}",
    "undefined-liquid-variable": "Undefined liquid variable: {engine_message}",
    "included-template-not-found": "Template not found: {engine_message}",
    "invalid-liquid": "Plain syntax error: Invalid Liquid{where}: {engine_message}",
    "link-not-relative": "Plain syntax error: Only relative links are allowed{where} (text: {text}, target: {target}).",
    "link-text-empty-or-not-plain": "Plain syntax error: Link{where} must have text specified (link: {target}).",
    "link-target-path-not-simplified": "Plain syntax error: Link {target}{where} must be written in clean form, as {clean}.",
    "link-in-unsupported-form": "Plain syntax error: Link{where} must be written inline as [text](target), not in reference style (text: {text}, target: {target}).",
    "linked-file-not-text": "Referenced resource '{target}' is a binary file. Only text files (e.g. .md, .txt, .json, .yaml) can be referenced from a .plain file.",
    "linked-file-no-longer-there": "Resource file '{target}' not found.",
    "base64-data-in-linked-file": "Referenced resource '{target}' contains a large base64-encoded blob ({length} characters), such as an embedded image. Inline base64 data is not supported. Remove the data from the resource. If the data should be used by the end software, save the data to a separate file and include the file path in the specification without it being a reference file.",
    "link-target-not-found": "Plain syntax error: Link {target}{where} does not exist. Linked resources are looked up relative to the following directories (highest to lowest precedence):\n{directory_lines}",
    "link-target-is-folder": "Plain syntax error: Link {target}{where} must be a file (resolved to {path}).",
    "link-target-outside-project-folders": "Plain syntax error: Link {target}{where} resolves to {path}, outside the entry module's directory and the template directories.",
    "link-to-plain-file": "Referenced resource '{target}'{where} is a .plain file. Referencing .plain files through Linked Resources is not supported. Please use the import section to include definitions or implementation/test requirements from another module.",
    "prohibited-character-in-value": "'{character}' is not a valid character for variable (value: '{value}').",
    'text-outside-functional-specs': 'Plain syntax error: Syntax error in {file}: Invalid specification (`{raw}`)',
    'unknown-section': 'Plain syntax error: Syntax error in {file}: Invalid specification heading (`{heading}`). Allowed headings: definitions, implementation reqs, test reqs, functional specs',
    'duplicate-section': 'Plain syntax error: Syntax error in {file}: Duplicate specification heading (`{heading}`)',
    'definitions-section-not-first': 'Plain syntax error: Syntax error in {file}: Definitions specification must be the first specification in the section (`definitions`)',
    'list-before-first-section': 'Plain syntax error: Syntax error in {file}: Missing specification heading (`{raw}`)',
    'block-outside-functional-specs': 'Plain syntax error: Syntax error in {file}: Invalid source structure (`{raw}`)',
    'list-item-empty-or-starts-with-comment': 'Plain syntax error: Syntax error in {file}: A list item is empty or opens with a comment. Write its text first, or remove the item.',
    'content-before-first-functionality': 'Plain syntax error: Syntax error in {file}: Content before the first `# <func-id>` heading in the functional specs section (`{raw}`). A functionality is a `# <func-id>` heading followed by its body; the previous syntax is not supported.',
    'functional-specs-without-functionality': "Plain syntax error: Syntax error in {file}: The 'functional specs' section has no `# <func-id>` heading. A functionality is a `# <func-id>` heading followed by its body; the previous syntax is not supported.",
    'heading-outside-functional-specs': 'Plain syntax error: Syntax error in {file}: A `# <func-id>` heading is allowed only in the functional specs section (`{raw}`).',
    'heading-not-level-one': 'Plain syntax error: Syntax error in {file}: Invalid heading level {level} (`{raw}`). A functionality heading is `# <func-id>`.',
    'invalid-func-id': 'Plain syntax error: Syntax error in {file}: Invalid func-id (`{raw}`). A func-id is lowercase letters and digits, with single hyphens between them.',
    'duplicate-func-id': 'Plain syntax error: Syntax error in {file}: Duplicate func-id `{func_id}`.',
    'functionality-without-body': 'Plain syntax error: Syntax error in {file}: Functionality `{func_id}` has no body.',
    'underlined-heading': 'Plain syntax error: Syntax error in {file}: A heading is written `# <func-id>`, not underlined with `=` or `-` (`{raw}`).',
    'line-joined-to-comment': 'Plain syntax error: Syntax error in {file}: This line continues the comment above it. Leave a blank line after the comment, or start this line with `>`.',
    'line-inside-html-block': 'Plain syntax error: Syntax error in {file}: This line is part of the HTML block above it, so it opens no functionality or section. End the HTML block before this line: close the comment or tag, or leave a blank line.',
    'test-section-in-module': 'Plain syntax error: Syntax error in {file}: The `{heading}` section is not allowed in a spec plain file; test scenarios live in test plain files.',
    "definition-not-starting-with-concept": "Syntax error: Invalid definition specification text: {markdown}. Should start with `- :<concept>:` (where <concept> is any string that does not contain `:`).",
    "invalid-concept-name": "Syntax error: Invalid concept: {candidate}. Should contain only letters, numbers, hyphens and dots.",
    "concept-list-item-not-one-concept": "Plain syntax error: Module '{module}' lists an invalid concept in {directive} (`{entry}`). Expected one concept token, e.g. :ConceptName:.",
    "test-file-frontmatter-not-yaml": "Plain syntax error: File '{file}' under a tests folder has invalid frontmatter: {yaml_error}",
    "test-file-without-module-and-func-id": "Plain syntax error: File '{file}' is under a tests folder but is not a test plain file: its frontmatter needs the keys `module:` and `func_id:`.",
    "test-file-empty-frontmatter-key": "Plain syntax error: Test plain file '{file}': the frontmatter key `{key}:` must be a non-empty string.",
    "test-file-unknown-frontmatter-key": "Plain syntax error: Test plain file '{file}' has the frontmatter key `{key}:`; only `module:` and `func_id:` are allowed.",
    'scenario-code-block-not-closed': "Plain syntax error: Syntax error in test plain file '{file}': Scenario `{scenario_id}` has a code fence that is not closed.",
    'scenario-without-text': "Plain syntax error: Syntax error in test plain file '{file}': Scenario `{scenario_id}` has no text.",
    'unknown-test-file-section': "Plain syntax error: Syntax error in test plain file '{file}': Invalid section (`{raw}`). A test plain file has the sections `***conformance tests***` and `***acceptance tests***`, in this order.",
    'duplicate-test-file-section': "Plain syntax error: Syntax error in test plain file '{file}': Duplicate section `***{heading}***`.",
    'test-file-sections-out-of-order': "Plain syntax error: Syntax error in test plain file '{file}': The `***acceptance tests***` section must come after `***conformance tests***`.",
    'scenario-before-first-section': "Plain syntax error: Syntax error in test plain file '{file}': Scenario `{scenario_id}` comes before the first section; a test plain file starts with `***conformance tests***`.",
    'invalid-scenario-id': "Plain syntax error: Syntax error in test plain file '{file}': Invalid scenario-id (`{raw}`). A scenario-id is lowercase letters and digits, with single hyphens between them.",
    'duplicate-scenario-id': "Plain syntax error: Syntax error in test plain file '{file}': Duplicate scenario-id `{scenario_id}`.",
    'content-before-first-test-file-section': "Plain syntax error: Syntax error in test plain file '{file}': Content before the first section (`{raw}`); a test plain file starts with `***conformance tests***`.",
    'content-before-first-scenario': "Plain syntax error: Syntax error in test plain file '{file}': Content before the first `# <scenario-id>` heading in the `{heading}` section (`{raw}`).",
    'test-file-line-joined-to-comment': "Plain syntax error: Syntax error in test plain file '{file}': This line continues the comment above it. Leave a blank line after the comment, or start this line with `>`.",
    'missing-test-file-section': "Plain syntax error: Test plain file '{file}' has no `***{heading}***` section.",
    "liquid-render-error": "Liquid error{where}: {engine_message}",
    "undefined-concept": "Syntax error: Concept {concept} is not defined in the definitions. {group}: {markdown}",
    "definition-from-requires-uses-concept-not-required": "Plain syntax error: Module '{module}' receives definitions that use concepts it does not see:\n{lines}",
    "func-id-not-found": "Functionality {func_id} does not exist.",
    "range-start-not-found": "Invalid start functionality ID: {start}. Valid IDs are: {id_list}.",
    "range-end-not-found": "Invalid end functionality ID: {end}. Valid IDs are: {id_list}.",
    "range-start-after-end": "Start functionality ID: {start} must be before end functionality ID: {end}.",
    "code-variable-with-two-values": "Code variable {name} has multiple values: {first_value} and {second_value}",
    "same-link-text-for-two-files": "The file {target} is linked to multiple linked resources with the same text: {text}",
    "same-file-under-two-link-texts": "The linked resource {text} is linked to multiple files: {target}",
    "undefined-concept-in-scenario": "Syntax error in test plain file '{file}': Concept {concept} used in scenario `{scenario_id}` is not defined in module '{module}'.",
    "duplicate-scenario-id-across-files": "Plain syntax error: Syntax error in test plain file '{file}': Duplicate scenario-id `{scenario_id}` for functionality '{module}:{func_id}'; it is first used in test plain file '{first_file}'.",
    "functionality-without-test-file": "Functionality {module}:{func_id} has no test plain file. Add one, by convention tests/{module}/{func_id}.plain, with the add-test-scenarios skill.",
    "test-file-for-missing-functionality": "Plain syntax error: Test plain file '{file}' binds to functionality '{module}:{func_id}', which module '{module}' does not have.",
    "config-file-in-two-places": "Config file '{config_name}' was found in two locations:\n  - Plain file directory: {plain_file_directory}\n  - Current working directory: {working_directory}\nRemove the config file from one of these locations to resolve the ambiguity.",
    "config-file-not-readable": "Error reading config file: {error}",
    "conformance-script-without-tests-folder": "conformance-tests-script is set in the config file, but no tests folder is given. Pass --tests-folder or set tests-folder in the config file.",
}


def _where(fields: dict[str, Any]) -> str:
    template = fields.get("template")
    line, column = fields.get("line"), fields.get("column")
    if line is not None and column is not None:
        if template:
            return f" at {template}:{line}:{column}"
        return f" at {line}:{column}"
    if template:
        return f" in {template}"
    return ""


def build_finding(
    finding_class: type,
    name: str,
    fields: dict[str, Any],
    about: dict[str, Any],
    line: int | None = None,
    parts: dict[str, Any] | None = None,
):
    values: dict[str, Any] = {}
    values.update(about)
    values.update(fields)
    if parts:
        values.update(parts)
    if name in ("invalid-liquid", "liquid-render-error"):
        values["where"] = _where(fields)
    if name.startswith("link-") and "where" not in values:
        values["where"] = ""
    if "concepts" in fields and name in (
        "concept-defined-twice", "required-concept-not-defined"
    ):
        values["concept_list"] = ", ".join(fields["concepts"])
    if name == "circular-definitions" and "header" not in values:
        n = fields["count"]
        values["header"] = (
            f"Plain syntax error: Found {n} cycle(s) in concept definitions. Cycles are not allowed."
            if n <= 10
            else "Plain syntax error: Found more than 10 cycles in concept definitions. "
            "Cycles are not allowed.\nShowing the first 10."
        )
        values["cycle_lines"] = "".join(
            f"\n\nCycle {i}: {c}\n" + "\n".join((parts or {}).get("defs", [[]] * 99)[i - 1])
            for i, c in enumerate(fields["cycles"], 1)
        )
    if name == "functionality-without-test-file":
        values["module"] = about["file"].removesuffix(".plain")
    if name == "undefined-concept":
        values["group"] = about.get("section", "")
    if name == "definition-from-requires-uses-concept-not-required":
        values["module"] = about["file"].removesuffix(".plain")
        values["lines"] = "\n".join(
            f"  {c}, used in `{d}`: add '{h}' to requires."
            for c, d, h in zip(
                fields["concepts"], fields["definitions"], fields["homes"]
            )
        )
    message = MESSAGES[name].format(**values)
    return finding_class(
        name=name, fields=dict(fields), about=dict(about), message=message, line=line
    )


def error_text(name: str, fields: dict[str, Any]) -> str:
    values = dict(fields)
    if "func_ids" in fields:
        values["id_list"] = "[" + ", ".join(f"'{f}'" for f in fields["func_ids"]) + "]"
    return MESSAGES[name].format(**values)
