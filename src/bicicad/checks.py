"""Verificações de montagem: folgas de pneu, toe overlap e orçamentos.

Limitações explícitas do modelo 2D lateral:

- A folga do pneu contra tubos centralizados (tubo do selim e tubo inferior)
  é medida no plano da roda. Contra o garfo, mede-se a folga vertical entre o
  topo do pneu e a coroa do garfo (``fork_crown_gap_mm``), que é a restrição
  real de um garfo reto no plano lateral.
- Escoras, vigas traseiras e lâminas do garfo ficam fora do plano do pneu em
  3D; a folga lateral delas não é calculada aqui (depende de largura de cubo,
  offset de escora e raio do tubo).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .bikefit import FitInput, FitResult
from .geometry import FrameGeometry, Point, segments

TIRE_CLEARANCE_MIN_MM = 6.0
TOE_OVERLAP_WARN_MM = 25.0
STEERER_CAP_MM = 5.0  # margem para tampa/expansor
STEERER_SPARE_WARN_MM = 100.0
SEATPOST_COMMON_MAX_MM = 400.0  # canote de estoque mais comum (300/350/400 mm)
BB_SHELL_INSET_MM = 40.0
FOOT_TOE_FRACTION = 0.35  # ponta do pé à frente da bola do pé

# Raio externo estimado dos tubos centralizados (mm).
TUBE_RADIUS_MM = {
    "seat_tube": 16.0,
    "down_tube": 22.0,
    "top_tube": 16.0,
    "head_tube": 18.0,
}


@dataclass(frozen=True)
class BuildChecks:
    """Resultado numérico das verificações de montagem."""

    tire_clearance_mm: float
    fork_crown_gap_mm: float
    toe_overlap_mm: float
    steerer_required_mm: float
    steerer_remaining_mm: float
    seatpost_min_length_mm: float
    seat_tube_usable_mm: float
    warnings: tuple[str, ...]


def _point_segment_distance(p: Point, a: Point, b: Point) -> float:
    dx, dy = b.x - a.x, b.y - a.y
    length2 = dx * dx + dy * dy
    if length2 < 1e-12:
        return math.hypot(p.x - a.x, p.y - a.y)
    t = ((p.x - a.x) * dx + (p.y - a.y) * dy) / length2
    t = max(0.0, min(1.0, t))
    qx, qy = a.x + t * dx, a.y + t * dy
    return math.hypot(p.x - qx, p.y - qy)


def check_build(
    geom: FrameGeometry,
    fit: FitResult,
    *,
    fork_steerer_length_mm: float | None = None,
    headset_stack_mm: float | None = None,
    stem_clamp_height_mm: float | None = None,
    seatpost_min_insertion_mm: float | None = None,
    foot_length_mm: float | None = None,
    cleat_offset_mm: float | None = None,
    spacer_stack_mm: float | None = None,
) -> BuildChecks:
    """Verifica folgas e orçamentos de montagem do conjunto quadro/garfo.

    Sem argumentos explícitos, usa os valores efetivos do ``FitInput`` que
    gerou ``fit`` (ou os padrões do modelo).
    """
    p = geom.params
    fit_in = fit.input if fit.input is not None else FitInput()
    if fork_steerer_length_mm is None:
        fork_steerer_length_mm = fit_in.fork_steerer_length_mm
    if headset_stack_mm is None:
        headset_stack_mm = fit_in.headset_stack_mm
    if stem_clamp_height_mm is None:
        stem_clamp_height_mm = fit_in.stem_clamp_height_mm
    if seatpost_min_insertion_mm is None:
        seatpost_min_insertion_mm = fit_in.seatpost_min_insertion_mm
    if foot_length_mm is None:
        foot_length_mm = fit_in.foot_length_mm
    if cleat_offset_mm is None:
        cleat_offset_mm = fit_in.cleat_offset_mm
    if spacer_stack_mm is None:
        spacer_stack_mm = fit_in.spacer_stack_mm
    crank = fit_in.crank_length_mm
    segs = segments(geom)
    radius = p.wheel_radius_mm
    wheel_centers = (("traseiro", geom.rear_axle), ("dianteiro", geom.front_axle))

    # Folga lateral no plano para tubos centralizados (pneu vs tubo).
    min_clear = float("inf")
    for _wheel_name, axle in wheel_centers:
        for tube_name in TUBE_RADIUS_MM:
            a, b = segs[tube_name]
            d = _point_segment_distance(axle, a, b)
            gap = d - radius - TUBE_RADIUS_MM[tube_name]
            if gap < min_clear:
                min_clear = gap

    fork_crown_gap = (geom.fork_crown.y) - (geom.front_axle.y + radius)

    # Toe overlap: ponta do pé no pedivela a 3h contra a borda traseira do pneu.
    # Usa os valores do FitInput efetivo quando disponíveis via parâmetros.
    toe_forward = FOOT_TOE_FRACTION * foot_length_mm - cleat_offset_mm
    toe_x = crank + toe_forward
    tire_rear_edge = geom.front_axle.x - radius
    toe_overlap = toe_x - tire_rear_edge

    # Orçamento do tubo de direção do garfo.
    required = (
        p.head_tube_length_mm
        + headset_stack_mm
        + spacer_stack_mm
        + stem_clamp_height_mm
        + STEERER_CAP_MM
    )
    remaining = fork_steerer_length_mm - required
    seatpost_min_length = fit.exposed_seatpost_mm + seatpost_min_insertion_mm
    seat_tube_usable = p.seat_tube_length_mm - BB_SHELL_INSET_MM

    warnings: list[str] = []
    if min_clear < TIRE_CLEARANCE_MIN_MM:
        warnings.append(
            f"pneu: folga lateral de {min_clear:.1f} mm para tubo centralizado "
            f"(mínimo {TIRE_CLEARANCE_MIN_MM:.0f} mm)"
        )
    if fork_crown_gap < TIRE_CLEARANCE_MIN_MM:
        warnings.append(
            f"pneu: folga de {fork_crown_gap:.1f} mm entre o topo do pneu e a "
            f"coroa do garfo (mínimo {TIRE_CLEARANCE_MIN_MM:.0f} mm)"
        )
    if toe_overlap > TOE_OVERLAP_WARN_MM:
        warnings.append(
            f"toe overlap: ponta do pé {toe_overlap:.1f} mm além da borda "
            f"traseira do pneu dianteiro (> {TOE_OVERLAP_WARN_MM:.0f} mm) — "
            "aumente o front center/chainstay ou reduza o pedivela"
        )
    if remaining < 0:
        warnings.append(
            f"tubo de direção: curto demais (faltam {abs(remaining):.1f} mm "
            f"para a caixa+espaçadores+avanço+tampa; necessário {required:.1f} mm)"
        )
    elif remaining < STEERER_CAP_MM:
        warnings.append(
            f"tubo de direção: margem para tampa/corte de apenas "
            f"{remaining:.1f} mm (mínimo {STEERER_CAP_MM:.0f} mm)"
        )
    elif remaining > STEERER_SPARE_WARN_MM:
        warnings.append(
            f"tubo de direção: sobram {remaining:.1f} mm acima do necessário "
            "(será cortado; confira altura final do guidão)"
        )
    if seat_tube_usable < seatpost_min_insertion_mm:
        warnings.append(
            f"canote: inserção mínima de {seatpost_min_insertion_mm:.0f} mm "
            f"excede a profundidade útil do tubo do selim "
            f"({seat_tube_usable:.0f} mm)"
        )
    if seatpost_min_length > SEATPOST_COMMON_MAX_MM:
        warnings.append(
            f"canote: comprimento total necessário (exposição + inserção) de "
            f"{seatpost_min_length:.0f} mm excede o canote comum de "
            f"{SEATPOST_COMMON_MAX_MM:.0f} mm — use um canote mais longo"
        )

    return BuildChecks(
        tire_clearance_mm=min_clear,
        fork_crown_gap_mm=fork_crown_gap,
        toe_overlap_mm=toe_overlap,
        steerer_required_mm=required,
        steerer_remaining_mm=remaining,
        seatpost_min_length_mm=seatpost_min_length,
        seat_tube_usable_mm=seat_tube_usable,
        warnings=tuple(warnings),
    )
