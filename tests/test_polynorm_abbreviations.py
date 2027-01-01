from __future__ import annotations

from abbr2words import get_expander


def test_german_initialisms_use_source_graphemes_and_preserve_context() -> None:
    expander = get_expander("de")
    assert expander.expand("Dipl.-Ing. Weber") == "Diplom Ingenieur Weber"
    assert expander.expand("GmbH") == "G m b H"
    assert expander.expand("AG") == "A G"
    assert expander.expand("Die GmbH meldet Insolvenz an.") == ("Die G m b H meldet Insolvenz an.")
    assert expander.expand("Muster GmbH.") == "Muster G m b H."
    assert expander.expand("Die AG wächst.") == "Die A G wächst."
