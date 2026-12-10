from corpus.loader import Entry
from corpus.validate import find_duplicates, normalize_text


def _e(id_: str, text: str) -> Entry:
    return Entry(id=id_, text=text, intent="x", region="es", features=())


def test_no_duplicates() -> None:
    assert find_duplicates([_e("a-1", "hola tio"), _e("a-2", "que pasa")]) == ([], [])


def test_exact_duplicates() -> None:
    problems, near = find_duplicates([_e("a-1", "hola"), _e("a-1", "hola")])
    assert any("duplicate id" in p for p in problems)
    assert any("duplicate text" in p for p in problems)
    assert near == []


def test_near_duplicates() -> None:
    problems, near = find_duplicates([_e("a-1", "¡Qué tal!"), _e("a-2", "que  tal")])
    assert problems == []
    assert len(near) == 1


def test_normalize_does_not_touch_input() -> None:
    assert normalize_text("  ¡Qué  TAL, tío! ") == "que tal tio"


def test_normalize_empty_and_punctuation_only() -> None:
    assert normalize_text("") == ""
    assert normalize_text("¿¿??!!...") == ""
    assert normalize_text("   \t\n ") == ""


def test_normalize_emoji_underscore_and_repeated_letters() -> None:
    assert normalize_text("holaaa 😂😂 _ qué_tal") == "holaaa quetal"


def test_normalize_is_idempotent() -> None:
    once = normalize_text("  Ñoño!!  Q  pasa,   tío?? ")
    assert normalize_text(once) == once


def test_normalize_unicode_forms_equal() -> None:
    assert normalize_text("qué") == normalize_text("qué") == "que"


def test_normalize_keeps_digits_and_distinct_words() -> None:
    assert normalize_text("xq 2 veces!!") == "xq 2 veces"
    assert normalize_text("tb") != normalize_text("también")


def test_same_id_different_text_only_id_problem() -> None:
    problems, near = find_duplicates([_e("a-1", "wenas"), _e("a-1", "q tal")])
    assert len(problems) == 1 and "duplicate id" in problems[0]
    assert near == []


def test_exact_text_dup_distinct_ids_not_near() -> None:
    problems, near = find_duplicates([_e("a-1", "ola k ase"), _e("a-2", "ola k ase")])
    assert len(problems) == 1 and "a-1, a-2" in problems[0]
    assert near == []


def test_near_group_of_three_is_single_report() -> None:
    _, near = find_duplicates(
        [_e("a-1", "Que tal"), _e("a-2", "qué tal?"), _e("a-3", "¿que tal?")]
    )
    assert len(near) == 1
    assert all(i in near[0] for i in ("a-1", "a-2", "a-3"))


def test_near_duplicate_reports_original_text() -> None:
    _, near = find_duplicates([_e("a-1", "Q TAL tío"), _e("a-2", "q tal tio")])
    assert "Q TAL tío" in near[0] and "q tal tio" in near[0]


def test_empty_input_and_generator() -> None:
    assert find_duplicates([]) == ([], [])
    assert find_duplicates(_e(f"a-{i}", f"frase {i}") for i in range(3)) == ([], [])


def test_exact_dup_with_mixed_near_variant() -> None:
    problems, near = find_duplicates(
        [_e("a-1", "wena"), _e("a-2", "wena"), _e("a-3", "Wena!")]
    )
    assert len(problems) == 1
    assert len(near) == 1


# --- ene (ñ) is a distinct letter ---------------------------------------------


def test_normalize_n_tilde_differs_from_n() -> None:
    assert normalize_text("año") != normalize_text("ano")
    assert normalize_text("año") == "año"


def test_normalize_n_tilde_case_insensitive() -> None:
    assert normalize_text("Año") == normalize_text("año")
    assert normalize_text("AÑO!!") == "año"


def test_normalize_other_accents_still_stripped() -> None:
    assert normalize_text("qué") == "que"
    assert normalize_text("tío") == "tio"
    assert normalize_text("¿Qué pasó, tío?") == "que paso tio"


def test_normalize_n_tilde_nfc_equals_nfd() -> None:
    nfc = "mañana"
    nfd = "mañana"
    assert nfc != nfd
    assert normalize_text(nfc) == normalize_text(nfd) == "mañana"


def test_normalize_n_tilde_idempotent() -> None:
    for text in ("Año nuevo!!", "ESPAÑA", "pequeño tío", "mañana"):
        once = normalize_text(text)
        assert normalize_text(once) == once


def test_normalize_tilde_on_non_n_is_dropped() -> None:
    assert normalize_text("ã") == "a"
    assert normalize_text("õ") == "o"


def test_no_false_positive_n_tilde_vs_n() -> None:
    pairs = [
        ("año", "ano"),
        ("cañón", "canon"),
        ("pequeño", "pequeno"),
        ("mañana", "manana"),
    ]
    for i, (a, b) in enumerate(pairs):
        assert find_duplicates([_e(f"a-{i}x", a), _e(f"a-{i}y", b)]) == ([], [])


def test_near_duplicate_n_tilde_case_and_punctuation() -> None:
    _, near = find_duplicates([_e("a-1", "Año!"), _e("a-2", "año")])
    assert len(near) == 1
    _, near = find_duplicates([_e("a-3", "AÑO"), _e("a-4", "año")])
    assert len(near) == 1


def test_near_duplicate_n_tilde_nfc_vs_nfd() -> None:
    _, near = find_duplicates([_e("a-1", "mañana"), _e("a-2", "mañana")])
    assert len(near) == 1


def test_validate_paths_n_tilde_not_near_duplicate(tmp_path) -> None:  # type: ignore[no-untyped-def]
    import json

    from corpus.validate import validate_paths

    def row(id_: str, text: str) -> str:
        return json.dumps(
            {"id": id_, "text": text, "intent": "x", "region": "es-ES",
             "features": ["typo"], "synthetic": True},
            ensure_ascii=False,
        )

    f = tmp_path / "a.jsonl"
    f.write_text(row("oye-0001", "ola este año") + "\n" + row("oye-0002", "ola este ano") + "\n", encoding="utf-8")
    assert validate_paths([f]) == []

    g = tmp_path / "b.jsonl"
    g.write_text(row("oye-0001", "ola este año") + "\n" + row("oye-0002", "Ola este AÑO!") + "\n", encoding="utf-8")
    assert [i.code for i in validate_paths([g]) if i.code == "near-duplicate"] == ["near-duplicate"]
