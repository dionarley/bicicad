"""Testes dos padrões de montagem (BB, eixos, freio, caixa de direção)."""

from __future__ import annotations

import pytest

from bicicad.standards import (
    AXLE_FRONT_OPTIONS,
    AXLE_REAR_OPTIONS,
    BB_OPTIONS,
    BRAKE_OPTIONS,
    HEADSET_OPTIONS,
    FrameStandards,
    validate_standards,
)


def test_opcoes_de_padroes_disponiveis() -> None:
    assert len(BB_OPTIONS) >= 3
    assert len(AXLE_REAR_OPTIONS) >= 3
    assert len(AXLE_FRONT_OPTIONS) >= 2
    assert len(BRAKE_OPTIONS) >= 3
    assert len(HEADSET_OPTIONS) >= 2
    for options in (BB_OPTIONS, AXLE_REAR_OPTIONS, AXLE_FRONT_OPTIONS, BRAKE_OPTIONS, HEADSET_OPTIONS):
        labels = [o.label for o in options]
        assert len(set(labels)) == len(labels)


def test_padrao_default_valido() -> None:
    std = FrameStandards()
    validate_standards(std)
    assert std.bb == "bsa68"
    assert std.axle_rear == "boost148"
    assert std.brake == "disc_flat_160"


def test_rejeita_padrao_desconhecido() -> None:
    with pytest.raises(ValueError, match="bb"):
        validate_standards(FrameStandards(bb="invalido"))
    with pytest.raises(ValueError, match="brake"):
        validate_standards(FrameStandards(brake="invalido"))
