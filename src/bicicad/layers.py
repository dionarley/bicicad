"""Camadas de desenho, perfis de tubo e mapeamento de destaque (P1)."""

from __future__ import annotations

from dataclasses import dataclass

HIGHLIGHT_COLOR = "#c2410c"
DETAIL_COLOR = "#5a6a70"
DETAIL_FILL = "#efeae0"


@dataclass(frozen=True)
class Layers:
    """Camadas ligáveis/desligáveis do desenho 2D."""

    frame: bool = True
    wheels: bool = True
    bikefit: bool = True
    dimensions: bool = True
    aux_line: bool = True
    ground: bool = True
    details: bool = True


# Diâmetro externo aproximado dos tubos (mm), usado como espessura da banda
# desenhada em duas linhas (contorno + miolo). Valores típicos de quadro de
# estrada em aço/alumínio; servem para leitura visual, não para fabricação.
TUBE_WIDTHS_MM: dict[str, float] = {
    "seat_tube": 16.0,
    "top_tube": 16.0,
    "head_tube": 18.0,
    "down_tube": 22.0,
    "chainstay": 12.0,
    "seat_stay": 10.0,
    "fork": 12.0,
    "fork_offset": 8.0,
}


@dataclass(frozen=True)
class Highlight:
    """O que acender quando um parâmetro do painel recebe foco."""

    tubes: tuple[str, ...] = ()
    dimensions: tuple[str, ...] = ()
    angles: tuple[str, ...] = ()
    wheels: bool = False


PARAM_HIGHLIGHTS: dict[str, Highlight] = {
    "seat_tube_angle_deg": Highlight(tubes=("seat_tube",), angles=("seat_angle",)),
    "head_tube_angle_deg": Highlight(
        tubes=("head_tube", "down_tube"), angles=("head_angle",)
    ),
    "seat_tube_length_mm": Highlight(tubes=("seat_tube", "seat_stay")),
    "head_tube_length_mm": Highlight(tubes=("head_tube",)),
    "chainstay_length_mm": Highlight(
        tubes=("chainstay",), dimensions=("chainstay",)
    ),
    "reach_mm": Highlight(tubes=("top_tube",), dimensions=("reach",)),
    "stack_mm": Highlight(tubes=("head_tube",), dimensions=("stack",)),
    "fork_length_mm": Highlight(tubes=("fork",)),
    "fork_offset_mm": Highlight(
        tubes=("fork_offset",), dimensions=("offset",)
    ),
    "bb_drop_mm": Highlight(dimensions=("bb_drop",)),
    "wheel_radius_mm": Highlight(wheels=True),
}
