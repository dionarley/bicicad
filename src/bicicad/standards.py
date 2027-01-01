"""Padrões de montagem do quadro: movimento central, eixos, freio e caixa.

As opções são listas de referência de mercado (padrões nominais, não cotas de
projeto). Mantê-las separadas da geometria permite gerar BOM/orçamento e
verificar compatibilidade de componentes sem alterar as cotas do quadro.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class StandardOption:
    """Opção de padrão de montagem."""

    key: str
    label: str
    width_mm: float | None = None
    note: str = ""


BB_OPTIONS: tuple[StandardOption, ...] = (
    StandardOption("bsa68", "BSA 68 mm (rosca inglesa)", 68.0),
    StandardOption("bsa73", "BSA 73 mm (rosca inglesa)", 73.0),
    StandardOption("bb86", "Press-fit BB86 (86,5 mm)", 86.5),
    StandardOption("pf30", "Press-fit PF30 (68/73 mm)", 73.0),
    StandardOption("t47", "T47 (rosca interna, 68/73 mm)", 68.0),
)

AXLE_FRONT_OPTIONS: tuple[StandardOption, ...] = (
    StandardOption("qr100", "Quick-release 100 mm", 100.0),
    StandardOption("thru100x12", "Thru-axle 100 x 12 mm", 100.0),
    StandardOption("thru100x15", "Thru-axle 100 x 15 mm", 100.0),
    StandardOption("boost110", "Thru-axle Boost 110 x 15 mm", 110.0),
)

AXLE_REAR_OPTIONS: tuple[StandardOption, ...] = (
    StandardOption("qr135", "Quick-release 135 mm", 135.0),
    StandardOption("thru142", "Thru-axle 142 x 12 mm", 142.0),
    StandardOption("boost148", "Thru-axle Boost 148 x 12 mm", 148.0),
    StandardOption("superboost157", "Thru-axle Super Boost 157 x 12 mm", 157.0),
)

BRAKE_OPTIONS: tuple[StandardOption, ...] = (
    StandardOption("rim", "Freio de aro (cantilever/V-brake)", None),
    StandardOption("disc_flat_140", "Disco flat mount 140 mm", None),
    StandardOption("disc_flat_160", "Disco flat mount 160 mm", None),
    StandardOption("disc_flat_180", "Disco flat mount 180 mm", None),
    StandardOption("disc_post_160", "Disco post mount 160 mm", None),
    StandardOption("disc_post_180", "Disco post mount 180 mm", None),
)

HEADSET_OPTIONS: tuple[StandardOption, ...] = (
    StandardOption("ec34_44", "Semi-integrada EC34/44", None),
    StandardOption("zs44_56", "Semi-integrada ZS44/56 (tapered)", None),
    StandardOption("is42_52", "Integrada IS42/52 (tapered)", None),
    StandardOption("is41_42", "Integrada IS41/42", None),
)


@dataclass(frozen=True)
class FrameStandards:
    """Padrões de montagem selecionados para o quadro."""

    bb: str = "bsa68"
    axle_rear: str = "boost148"
    axle_front: str = "boost110"
    brake: str = "disc_flat_160"
    headset: str = "zs44_56"


def _validate_choice(field: str, value: str, options: tuple[StandardOption, ...]) -> None:
    keys = {o.key for o in options}
    if value not in keys:
        raise ValueError(
            f"{field}: padrão {value!r} desconhecido "
            f"(opções: {', '.join(sorted(keys))})"
        )


def validate_standards(standards: FrameStandards) -> None:
    """Valida os padrões de montagem contra as opções conhecidas."""
    _validate_choice("bb", standards.bb, BB_OPTIONS)
    _validate_choice("axle_rear", standards.axle_rear, AXLE_REAR_OPTIONS)
    _validate_choice("axle_front", standards.axle_front, AXLE_FRONT_OPTIONS)
    _validate_choice("brake", standards.brake, BRAKE_OPTIONS)
    _validate_choice("headset", standards.headset, HEADSET_OPTIONS)


def option_label(value: str, options: tuple[StandardOption, ...]) -> str:
    """Rótulo legível de uma opção (ou o próprio valor se desconhecido)."""
    for option in options:
        if option.key == value:
            return option.label
    return value


def standards_to_dict(standards: FrameStandards) -> dict[str, str]:
    return asdict(standards)
