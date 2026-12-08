from plain_parser import read_project


def _write(tmp_path, name, data):
    (tmp_path / name).write_bytes(data if isinstance(data, bytes) else data.encode())


def test_extension(tmp_path):
    for p, suffix in (("main.txt", ".txt"), ("main", ""), (".plain", "")):
        r = read_project(p, [str(tmp_path)], [], False, False)
        assert r.modules is None
        assert [(f.name, f.fields) for f in r.findings] == [
            ("file-extension-not-plain", {"suffix": suffix})
        ]


def test_not_found_and_first_dir(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir(), b.mkdir()
    r = read_project("x/main.plain", [str(a), str(b)], [], False, False)
    assert r.modules is None
    assert [(f.name, f.fields) for f in r.findings] == [
        ("module-not-found", {"module": "main"})
    ]
    good = open("tests/data/well-formed.plain", "rb").read()
    _write(b, "main.plain", good)
    _write(a, "main.plain", b"***implementation reqs***\n\n- r\n\n***functional specs***\n\n# f\nbody\n")
    r = read_project("main.plain", [str(a), str(b)], [], False, False)
    assert r.findings == []
    assert r.modules[0]["tree"]["implementation reqs"] == [{"markdown": "- r"}]


def test_not_utf8(tmp_path):
    _write(tmp_path, "main.plain", b"\xff\xfe")
    r = read_project("main.plain", [str(tmp_path)], [], False, False)
    assert r.modules is None
    assert [(f.name, f.about) for f in r.findings] == [
        ("file-not-utf8", {"file": "main.plain"})
    ]


def _mod(tmp_path, name, imports, item, extra=""):
    fm = "---\nimport:\n" + "".join(f"  - {i}\n" for i in imports) + "---\n" if imports else ""
    p = tmp_path / (name + ".plain")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(fm + f"***implementation reqs***\n\n- {item}\n{extra}")


def _items(r):
    return [i["markdown"] for i in r.modules[0]["tree"]["implementation reqs"]]


def test_single_module_chain(tmp_path):
    _mod(tmp_path, "main", [], "m", "\n***functional specs***\n\n# f\nbody\n")
    r = read_project("main.plain", [str(tmp_path)], [], False, False)
    assert len(r.modules) == 1 and _items(r) == ["- m"]


def test_imports_order_and_once(tmp_path):
    _mod(tmp_path, "c", [], "c")
    _mod(tmp_path, "a", ["c"], "a")
    _mod(tmp_path, "b", ["c"], "b")
    _mod(tmp_path, "main", ["a", "b"], "m", "\n***functional specs***\n\n# f\nbody\n")
    r = read_project("main.plain", [str(tmp_path)], [], False, False)
    assert r.findings == []
    assert _items(r) == ["- c", "- a", "- b", "- m"]


def test_import_lookup_subdir_and_missing(tmp_path):
    _mod(tmp_path, "lib/shared", [], "s", "\n- :Implementation:\n")
    _mod(tmp_path, "main", ["lib/shared", "nope"], "m", "\n***functional specs***\n\n# f\nbody\n")
    r = read_project("main.plain", [str(tmp_path)], [], False, False)
    assert _items(r)[0] == "- s"
    assert [(f.name, f.fields, f.about) for f in r.findings] == [
        ("module-not-found", {"module": "nope"}, {"file": "main.plain"})
    ]


def test_imported_findings_once(tmp_path):
    (tmp_path / "lib").mkdir()
    (tmp_path / "lib/bad.plain").write_text("***implementation reqs***\n\n- {{ x }}\n")
    _mod(tmp_path, "a", ["lib/bad"], "a")
    _mod(tmp_path, "main", ["lib/bad", "a"], "m", "\n***functional specs***\n\n# f\nbody\n")
    r = read_project("main.plain", [str(tmp_path)], [], False, False)
    assert [(f.name, f.about["file"]) for f in r.findings] == [
        ("undefined-liquid-variable", "lib/bad.plain")
    ]


def test_circular_import(tmp_path):
    _mod(tmp_path, "b", ["main"], "b")
    _mod(tmp_path, "main", ["b"], "m", "\n***functional specs***\n\n# f\nbody\n")
    r = read_project("main.plain", [str(tmp_path)], [], False, False)
    assert sorted(((f.name, f.fields, f.about) for f in r.findings), key=repr) == sorted([
        ("circular-import", {"module": "b"}, {"file": "main.plain"}),
        ("circular-import", {"module": "main"}, {"file": "b.plain"}),
        ("imported-module-with-functional-specs", {"module": "main"}, {"file": "b.plain"}),
    ], key=repr)


def test_import_with_functional_specs(tmp_path):
    (tmp_path / "lib.plain").write_text(
        open("tests/data/well-formed.plain").read()
    )
    _mod(tmp_path, "main", ["lib"], "m", "\n***functional specs***\n\n# f\nbody\n")
    r = read_project("main.plain", [str(tmp_path)], [], False, False)
    assert [(f.name, f.fields, f.about) for f in r.findings] == [
        ("imported-module-with-functional-specs", {"module": "lib"}, {"file": "main.plain"})
    ]


def test_requires_chain_merges_imports_into_each(tmp_path):
    _mod(tmp_path, "shared", [], "s")
    (tmp_path / "base.plain").write_text(
        "---\nimport: shared\n---\n***implementation reqs***\n\n- b\n\n***functional specs***\n\n# g\nbody\n"
    )
    (tmp_path / "main.plain").write_text(
        "---\nimport: shared\nrequires: base\n---\n***implementation reqs***\n\n- m\n\n***functional specs***\n\n# f\nbody\n"
    )
    r = read_project("main.plain", [str(tmp_path)], [], False, False)
    assert r.findings == []
    assert [m["name"] for m in r.modules] == ["base", "main"]
    assert [m["tree"]["implementation reqs"][0]["markdown"] for m in r.modules] == ["- s", "- s"]


def _names(r):
    return sorted((f.name, f.fields.get("concept"), f.about["file"]) for f in r.findings)


def test_exported_concepts(tmp_path):
    lib = "---\nexported_concepts:\n  - ':Y:'\n  - ':Z:'\n---\n***definitions***\n\n- :Y: is y.\n"
    _write(tmp_path, "lib.plain", lib)
    main = (
        "---\nimport: lib\nexported_concepts:\n  - ':Y:'\n  - ':Q:'\n  - ':UnitTests:'\n---\n"
        "***definitions***\n\n- :A: is a.\n\n***implementation reqs***\n\n- r\n\n"
        "***functional specs***\n\n# f\nbody\n"
    )
    _write(tmp_path, "main.plain", main)
    r = read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)
    assert _names(r) == sorted(
        [
            ("undefined-concept-exported", ":Z:", "lib.plain"),
            ("undefined-concept-exported", ":Q:", "main.plain"),
            ("predefined-concept-exported", ":UnitTests:", "main.plain"),
        ]
    )


def test_exported_skipped_with_unmerged_import(tmp_path):
    main = (
        "---\nimport: gone\nexported_concepts: ':Q:'\n---\n"
        "***functional specs***\n\n# f\nbody\n"
    )
    _write(tmp_path, "main.plain", main)
    r = read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)
    assert [f.name for f in r.findings] == ["module-not-found"]


def test_renderable_module(tmp_path):
    _write(tmp_path, "a.plain", "***implementation reqs***\n\n- r\n")
    r = read_project(str(tmp_path / "a.plain"), [str(tmp_path)], [], False, False)
    assert [f.name for f in r.findings] == ["missing-functional-specs"]
    assert r.findings[0].about == {"file": "a.plain"}
    _write(tmp_path, "b.plain", "***functional specs***\n\n# f\nbody\n")
    r = read_project(str(tmp_path / "b.plain"), [str(tmp_path)], [], False, False)
    assert [f.name for f in r.findings] == ["missing-implementation-reqs"]
    _write(tmp_path, "c.plain", "---\nimport: a\n---\n***functional specs***\n\n# f\nbody\n")
    r = read_project(str(tmp_path / "c.plain"), [str(tmp_path)], [], False, False)
    assert r.findings == []


def _req(tmp_path, name, requires, body="***implementation reqs***\n\n- r\n\n***functional specs***\n\n# f\nbody\n"):
    fm = "---\nrequires: [%s]\n---\n" % ", ".join(requires) if requires else ""
    _write(tmp_path, name + ".plain", fm + body)


def _go(tmp_path, name="m"):
    return read_project(str(tmp_path / (name + ".plain")), [str(tmp_path)], [], False, False)


def test_requires_one_line_any_order(tmp_path):
    _req(tmp_path, "c", [])
    _req(tmp_path, "b", ["c"])
    _req(tmp_path, "m", ["c", "b"])
    r = _go(tmp_path)
    assert r.findings == []
    assert [m["name"] for m in r.modules] == ["c", "b", "m"]


def test_requires_not_in_one_line(tmp_path):
    for n in "abc":
        _req(tmp_path, n, [])
    _req(tmp_path, "m", ["a", "b", "c"])
    r = _go(tmp_path)
    got = [(f.name, f.fields, f.about) for f in r.findings]
    assert got == [("required-modules-not-in-one-line", {"module": "b"}, {"file": "m.plain"})]


def test_requires_line_unchecked_when_missing(tmp_path):
    _req(tmp_path, "a", [])
    _req(tmp_path, "m", ["a", "nope", "zz"])
    assert {f.name for f in _go(tmp_path).findings} == {"module-not-found"}


def test_requires_cycle(tmp_path):
    _req(tmp_path, "b", ["m"])
    _req(tmp_path, "m", ["b", "m"])
    r = _go(tmp_path)
    got = sorted((f.name, f.fields["module"], f.about["file"]) for f in r.findings)
    assert ("circular-requires", "m", "m.plain") in got
    assert ("circular-requires", "b", "m.plain") in got or ("circular-requires", "m", "b.plain") in got


def test_required_module_renderable(tmp_path):
    _req(tmp_path, "b", [], "***implementation reqs***\n\n- r\n")
    _req(tmp_path, "m", ["b"])
    r = _go(tmp_path)
    assert [(f.name, f.about) for f in r.findings] == [
        ("missing-functional-specs", {"file": "b.plain"})
    ]


_IMPL = "***implementation reqs***\n\n- r\n\n"
_FUNC = "***functional specs***\n\n# f\nbody\n"


def _recv(tmp_path, base_fm, main_fm="requires: base\n"):
    _write(
        tmp_path,
        "base.plain",
        f"---\n{base_fm}---\n***definitions***\n\n- :A: first\n- :B: second\n\n"
        + _IMPL + _FUNC,
    )
    _write(tmp_path, "main.plain", f"---\n{main_fm}---\n" + _IMPL + _FUNC)
    return read_project("main.plain", [str(tmp_path)], [], False, False)


def test_received_definitions(tmp_path):
    r = _recv(tmp_path, "exported_concepts:\n  - ':B:'\n")
    assert r.findings == []
    assert r.modules[1]["tree"]["definitions"] == [{"markdown": "- :B: second"}]
    assert list(r.modules[1]["tree"]) == ["definitions", "implementation reqs", "functional specs"]
    assert "definitions" in r.modules[0]["tree"]
    assert r.modules[0]["tree"]["definitions"] == [
        {"markdown": "- :A: first"}, {"markdown": "- :B: second"}
    ]


def test_received_none_after_walk_fault(tmp_path):
    r = _recv(tmp_path, "exported_concepts:\n  - ':B:'\n", "requires: [base, gone]\n")
    assert r.modules is None


def test_reexport_received_undefined(tmp_path):
    _write(tmp_path, "base.plain", "---\nexported_concepts:\n  - ':A:'\n---\n***definitions***\n\n- :A: x\n\n" + _IMPL + _FUNC)
    _write(tmp_path, "mid.plain", "---\nrequires: base\nexported_concepts:\n  - ':A:'\n---\n" + _IMPL + _FUNC)
    r = read_project("mid.plain", [str(tmp_path)], [], False, False)
    assert [(f.name, f.fields) for f in r.findings] == [
        ("undefined-concept-exported", {"concept": ":A:"})
    ]


def _lm(body):
    return "***implementation reqs***\n\n- r\n\n***functional specs***\n\n# f\n" + body + "\n"


def test_link_collection(tmp_path):
    _write(tmp_path, "x.md", "x")
    _write(tmp_path, "y.md", "y")
    _write(tmp_path, "main.plain", _lm("[a](x.md) and [a](y.md) and [b](x.md)"))
    r = read_project("main.plain", [str(tmp_path)], [], False, False)
    got = [(f.name, f.fields, f.about) for f in r.findings]
    assert got == [
        ("same-link-text-for-two-files", {"target": "x.md", "text": "a"}, {"file": "main.plain"}),
        ("same-file-under-two-link-texts", {"text": "a", "target": "x.md"}, {"file": "main.plain"}),
        ("same-link-text-for-two-files", {"target": "y.md", "text": "a"}, {"file": "main.plain"}),
        ("same-file-under-two-link-texts", {"text": "b", "target": "x.md"}, {"file": "main.plain"}),
    ]


def test_link_collection_per_module(tmp_path):
    _write(tmp_path, "x.md", "x")
    _write(tmp_path, "y.md", "y")
    _write(tmp_path, "base.plain", _lm("[a](x.md)"))
    _write(tmp_path, "main.plain", "---\nrequires: base\n---\n" + _lm("[a](y.md)"))
    r = read_project("main.plain", [str(tmp_path)], [], False, False)
    assert r.findings == []


def _cm(front, defs=""):
    d = "***definitions***\n\n" + defs + "\n\n" if defs else ""
    return front + d + _lm("x")


def test_duplicate_concepts(tmp_path):
    _write(tmp_path, "lib.plain", "---\n---\n***definitions***\n\n- :A:, :B: x\n\n- :B: y\n\n- :Implementation: z\n\n- :A: q\n")
    _write(tmp_path, "main.plain", "---\nimport: lib\n---\n***definitions***\n\n- :C: c\n\n- :B: again\n\n" + _lm("x").lstrip())
    r = read_project("main.plain", [str(tmp_path)], [], False, False)
    assert [(f.name, f.fields, f.about) for f in r.findings] == [
        ("concept-defined-twice", {"concepts": [":A:", ":B:", ":Implementation:"]}, {"file": "main.plain"})
    ]


def test_required_concepts(tmp_path):
    _write(tmp_path, "a.plain", "---\nrequired_concepts:\n  - ':Z:'\n  - ':Y:'\n---\n***implementation reqs***\n\n- r\n")
    _write(tmp_path, "b.plain", "---\nrequired_concepts:\n  - ':Z:'\n  - ':D:'\n---\n***implementation reqs***\n\n- r\n")
    _write(tmp_path, "main.plain", "---\nimport: [a, b]\n---\n***definitions***\n\n- :D: d\n\n" + _lm("x"))
    r = read_project("main.plain", [str(tmp_path)], [], False, False)
    assert [(f.name, f.fields, f.about) for f in r.findings] == [
        ("required-concept-not-defined", {"concepts": [":Z:", ":Y:"]}, {"file": "main.plain"})
    ]
    _write(tmp_path, "main.plain", "---\nimport: [a, b]\n---\n***definitions***\n\n- :D:, :Z:, :Y: d\n\n" + _lm("x"))
    assert read_project("main.plain", [str(tmp_path)], [], False, False).findings == []
    # own required_concepts are not checked for the entry module
    _write(tmp_path, "main.plain", "---\nrequired_concepts:\n  - ':Q:'\n---\n" + _lm("x"))
    assert read_project("main.plain", [str(tmp_path)], [], False, False).findings == []


def test_required_concepts_passed_up(tmp_path):
    _write(tmp_path, "low.plain", "---\nrequired_concepts:\n  - ':Q:'\n---\n***implementation reqs***\n\n- r\n")
    _write(tmp_path, "mid.plain", "---\nimport: [low]\n---\n***implementation reqs***\n\n- r\n")
    _write(tmp_path, "main.plain", "---\nimport: [mid]\n---\n" + _lm("x"))
    r = read_project("main.plain", [str(tmp_path)], [], False, False)
    assert [(f.name, f.fields, f.about) for f in r.findings] == [
        ("required-concept-not-defined", {"concepts": [":Q:"]}, {"file": "main.plain"})
    ]
    _write(tmp_path, "main.plain", "---\nimport: [mid]\n---\n***definitions***\n\n- :Q: q\n\n" + _lm("x"))
    assert read_project("main.plain", [str(tmp_path)], [], False, False).findings == []


def test_required_concepts_through_requires(tmp_path):
    _write(tmp_path, "base.plain", "---\nexported_concepts:\n  - ':Q:'\nrequired_concepts:\n  - ':Zz:'\n---\n***definitions***\n\n- :Q: q\n\n" + _lm("b"))
    _write(tmp_path, "lib.plain", "---\nrequired_concepts:\n  - ':Q:'\n---\n***implementation reqs***\n\n- r\n")
    _write(tmp_path, "main.plain", "---\nrequires: [base]\nimport: [lib]\n---\n" + _lm("x"))
    r = read_project("main.plain", [str(tmp_path)], [], False, False)
    assert [(f.name, f.fields) for f in r.findings] == [
        ("required-concept-not-defined", {"concepts": [":Q:"]})
    ]


def _cyc(tmp_path, defs):
    body = "***definitions***\n\n" + "".join(f"- {d}\n\n" for d in defs)
    _write(tmp_path, "main.plain", body + _lm("x"))
    r = read_project("main.plain", [str(tmp_path)], [], False, False)
    return [f for f in r.findings if f.name == "circular-definitions"]


def test_definition_cycles(tmp_path):
    (f,) = _cyc(tmp_path, [":A: uses :B:", ":B: uses :C:", ":C: uses :A:"])
    assert f.fields == {"count": 1, "cycles": [":A: -> :B: -> :C: -> :A:"]}
    assert f.about == {"file": "main.plain"}
    assert "Found 1 cycle(s)" in f.message and "Cycle 1: :A: -> :B:" in f.message
    # order: A's definition uses D, D uses B, B uses A
    (f,) = _cyc(tmp_path, [":A: :D:", ":B: :A:", ":D: :B:"])
    assert f.fields["cycles"] == [":A: -> :D: -> :B: -> :A:"]


def test_definition_no_cycle(tmp_path):
    assert _cyc(tmp_path, [":A:, :B: uses :A:", ":C: uses :B: and :Z:"]) == []
    assert _cyc(tmp_path, [":A: uses :A:"]) == []
    assert _cyc(tmp_path, [":A: :B:", ":B: :A:", ":A: again"]) == []


def test_elementary_cycles_order_and_limit(tmp_path):
    (f,) = _cyc(tmp_path, [":A: :B:", ":B: :A: :C:", ":C: :B:"])
    assert f.fields["cycles"] == [":A: -> :B: -> :A:", ":B: -> :C: -> :B:"]
    names = [f":N{i}:" for i in range(5)]
    (f,) = _cyc(tmp_path, [f"{n} " + " ".join(names) for n in names])
    assert f.fields["count"] == 11 and len(f.fields["cycles"]) == 10
    assert "more than 10" in f.message


def test_test_file_discovery(tmp_path):
    import os
    from plain_parser import read_project

    (tmp_path / "main.plain").write_text(open("tests/data/well-formed.plain").read())
    t = tmp_path / "tests"
    (t / "sub").mkdir(parents=True)
    body = "---\nmodule: main\nfunc_id: entry-point\n---\n\n***conformance tests***\n\n# %s\nIt runs.\n\n***acceptance tests***\n"
    (t / "sub" / "a.plain").write_text(body % "second")
    (t / "z.plain").write_text(body % "first")
    (t / "x.txt").write_text("junk")
    r = read_project(str(tmp_path / "main.plain"), [str(tmp_path)],
                     [str(tmp_path / "nope"), str(t)], False, False)
    assert [f["name"] for f in r.test_files] == ["tests/z.plain", "tests/sub/a.plain"]
    fn = r.modules[0]["tree"]["functional specs"][0]
    assert [s["id"] for s in fn["conformance_tests"]] == ["first", "second"]
    assert r.resources == {} and r.findings == []
    r = read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [], False, False)
    assert r.resources is None and r.test_files is None


def test_test_file_binding(tmp_path):
    from plain_parser import read_project

    (tmp_path / "main.plain").write_text(open("tests/data/well-formed.plain").read())
    t = tmp_path / "tests"
    t.mkdir()
    hdr = "---\nmodule: %s\nfunc_id: %s\n---\n\n***conformance tests***\n"
    (t / "a.plain").write_text(hdr % ("main", "nope") + "# ok\nText.\n\n***acceptance tests***\n")
    # other module: passed over, body unread (would fail structure otherwise)
    (t / "b.plain").write_text(hdr % ("other", "x") + "junk ***acceptance tests***\n# Bad id\n")
    r = read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [str(t)], False, False)
    assert [f.name for f in r.findings] == ["test-file-for-missing-functionality"]
    f = r.findings[0]
    assert f.fields == {"file": "tests/a.plain", "module": "main", "func_id": "nope"}
    assert r.test_files == []


def _scn_project(tmp_path, files, defs=""):
    from plain_parser import read_project

    src = open("tests/data/well-formed.plain").read()
    if defs:
        src = "***definitions***\n\n" + defs + "\n" + src
    (tmp_path / "main.plain").write_text(src)
    t = tmp_path / "tests"
    t.mkdir()
    hdr = "---\nmodule: main\nfunc_id: entry-point\n---\n\n"
    for n, body in files.items():
        (t / n).write_text(hdr + body)
    return read_project(str(tmp_path / "main.plain"), [str(tmp_path)], [str(t)], False, False)


def test_scenario_concepts(tmp_path):
    r = _scn_project(
        tmp_path,
        {"a.plain": "***conformance tests***\n\n# one\nUses :Known: and :Nope: and :UnitTests: and :Nope:.\n\n***acceptance tests***\n"},
        "- :Known: is a thing.\n",
    )
    assert [(f.name, f.fields, f.about) for f in r.findings] == [
        (
            "undefined-concept-in-scenario",
            {"concept": ":Nope:", "module": "main"},
            {"file": "tests/a.plain", "section": "conformance tests", "scenario_id": "one"},
        )
    ]
    assert r.findings[0].line == 8


def test_scenario_merge(tmp_path):
    r = _scn_project(
        tmp_path,
        {
            "a.plain": "***conformance tests***\n\n# one\nText.\n\n***acceptance tests***\n",
            "b.plain": "***conformance tests***\n\n***acceptance tests***\n\n# one\nText.\n",
        },
    )
    assert [(f.name, f.fields, f.about) for f in r.findings] == [
        (
            "duplicate-scenario-id-across-files",
            {"module": "main", "func_id": "entry-point", "first_file": "tests/a.plain"},
            {"file": "tests/b.plain", "section": "acceptance tests", "scenario_id": "one"},
        )
    ]


def test_functionality_without_test_file(tmp_path):
    from plain_parser import read_project

    (tmp_path / "main.plain").write_text(open("tests/data/well-formed.plain").read())
    t = tmp_path / "tests"
    t.mkdir()
    args = (str(tmp_path / "main.plain"), [str(tmp_path)], [str(t)])
    r = read_project(*args, False, False)
    assert r.findings == []
    r = read_project(*args, True, False)
    assert [f.name for f in r.findings] == ["functionality-without-test-file"]
    f = r.findings[0]
    assert f.fields == {}
    assert f.about == {"file": "main.plain", "section": "functional specs", "func_id": "entry-point"}
    assert f.line is not None
    (t / "a.plain").write_text(
        "---\nmodule: main\nfunc_id: entry-point\n---\n\n***conformance tests***\n\n***acceptance tests***\n"
    )
    r = read_project(*args, True, False)
    assert r.findings == []
