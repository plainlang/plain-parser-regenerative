# Errors

Each YAML file in this folder is a topic file: a set of named errors about one topic, shaped as `schema.json` says. A rule in a core module cites an error by its name, such as `frontmatter-not-yaml`, and never by its message.

## A finding

A finding of an entry carries:

- its name,
- a value for each of its fields, an optional field only when it has a value,
- its `about`, which says where in a file the fault is,
- its text: the entry's message with every placeholder filled.

## Placeholders

A placeholder in a message is `{name}`, where the name is a field of the entry, one of its parts, or a part of the finding's `about`.

- A field or a part of `about` is filled with its value.
- A part is a text the entry says how to build, usually from other fields.
- A field marked `from` holds text or a number a library or the machine writes. No rule fixes it.

## What a field holds

Unless the rule that cites the error says otherwise:

| Field | Holds |
|---|---|
| `template` | the name of a template, or the path it was found at |
| `raw` | the text of a block, as the rule that cites the error says |
| `heading` | the text between the asterisks of a section marker |
