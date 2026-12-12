import pytest

from corpus.anonymize import anonymize, find_pii


@pytest.mark.parametrize(
    "text,expected",
    [
        ("escribeme a juan.perez@gmail.com ya", "escribeme a <EMAIL> ya"),
        ("llama al 612 345 678 porfa", "llama al <TELEFONO> porfa"),
        ("mi movil es +34 612345678", "mi movil es <TELEFONO>"),
        ("es el 612-345-678", "es el <TELEFONO>"),
        ("es el 912 34 56 78", "es el <TELEFONO>"),
        ("iban ES91 2100 0418 4502 0005 1332 ok", "iban <IBAN> ok"),
        ("ES9121000418450200051332", "<IBAN>"),
        ("mi dni 12345678Z jeje", "mi dni <DNI> jeje"),
        ("nie X1234567L", "nie <DNI>"),
        ("tarjeta 4111 1111 1111 1111 q va", "tarjeta <TARJETA> q va"),
        ("vivo en calle Mayor 12 xq si", "vivo en <DIRECCION> xq si"),
        ("en Avenida de la Paz, 45 vale", "en <DIRECCION> vale"),
    ],
)
def test_replaces_pii(text, expected):
    assert anonymize(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "tengo 3 hijos",
        "quedamos a las 10 30",
        "Q tal, nesesito ayuda xfa",
        "son 25 euros y 3 dias",
        "",
    ],
)
def test_no_pii_unchanged(text):
    assert find_pii(text) == []
    assert anonymize(text) == text


def test_preserves_rest_exactly():
    text = "  ola  KIERO  mi correo: a@b.es   gracias  "
    assert anonymize(text) == "  ola  KIERO  mi correo: <EMAIL>   gracias  "


def test_findings_have_offsets():
    text = "hola a@b.es"
    (f,) = find_pii(text)
    assert (f.kind, f.start, f.end, f.text) == ("EMAIL", 5, 11, "a@b.es")


def test_names_optional_no_heuristic():
    text = "soy Maria Lopez"
    assert anonymize(text) == text
    assert anonymize(text, names=["maria", "Lopez"]) == "soy <NOMBRE> <NOMBRE>"
    assert anonymize("mariano", names=["maria"]) == "mariano"


def test_no_overlap_card_vs_phone():
    assert anonymize("4111 1111 1111 1111") == "<TARJETA>"
