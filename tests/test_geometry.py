"""Testes para o módulo de geometria do quadro (TDD)."""

from __future__ import annotations

import math

import pytest

from bicicad.geometry import FrameParams, calculate_geometry, segments


def test_bb_origem() -> None:
    """O movimento central deve estar em (0, 0)."""
    params = FrameParams()
    geom = calculate_geometry(params)
    assert geom.bb.x == 0.0
    assert geom.bb.y == 0.0


def test_seat_tube_top_posicao() -> None:
    """O topo do tubo do selim fica acima e atrás do BB, conforme o ângulo."""
    params = FrameParams(seat_tube_angle_deg=73.0, seat_tube_length_mm=520.0)
    geom = calculate_geometry(params)
    ang = math.radians(73.0)
    assert geom.seat_tube_top.x < 0  # atrás do BB
    assert geom.seat_tube_top.y > 0  # acima do BB
    assert abs(geom.seat_tube_top.x - (-520.0 * math.cos(ang))) < 1e-6
    assert abs(geom.seat_tube_top.y - (520.0 * math.sin(ang))) < 1e-6


def test_rear_axle_acima_do_bb() -> None:
    """O eixo traseiro fica atrás do BB e ACIMA dele (bb_drop)."""
    params = FrameParams(chainstay_length_mm=410.0, bb_drop_mm=70.0)
    geom = calculate_geometry(params)
    assert geom.rear_axle.x < 0
    assert geom.rear_axle.y > 0
    assert abs(geom.rear_axle.x - (-math.sqrt(410.0**2 - 70.0**2))) < 1e-6
    assert abs(geom.rear_axle.y - 70.0) < 0.01


def test_head_tube_angulo_correto() -> None:
    """A direção desce para frente, com ângulo em relação à horizontal."""
    params = FrameParams(head_tube_angle_deg=72.5, head_tube_length_mm=120.0)
    geom = calculate_geometry(params)
    dx = geom.head_tube_base.x - geom.head_tube_top.x
    dy = geom.head_tube_base.y - geom.head_tube_top.y
    ang = math.radians(72.5)
    assert dx > 0  # base à frente do topo
    assert dy < 0  # base abaixo do topo
    assert abs(dx - 120.0 * math.cos(ang)) < 1e-6
    assert abs(dy - (-120.0 * math.sin(ang))) < 1e-6


def test_eixos_alinhados_na_mesma_altura() -> None:
    """As duas rodas devem ter o mesmo centro de altura (Y = bb_drop)."""
    params = FrameParams()
    geom = calculate_geometry(params)
    assert abs(geom.front_axle.y - geom.rear_axle.y) < 1e-6
    assert abs(geom.front_axle.y - params.bb_drop_mm) < 1e-6
    assert abs(geom.rear_axle.y - params.bb_drop_mm) < 1e-6


def test_eixo_dianteiro_a_frente_do_bb() -> None:
    """O eixo dianteiro deve ficar à frente do BB e à frente do eixo traseiro."""
    geom = calculate_geometry(FrameParams())
    assert geom.front_axle.x > 0
    assert geom.front_axle.x > geom.rear_axle.x


def test_trail_padrao_realista() -> None:
    """O trail do quadro padrão deve ser positivo e plausível (~53 mm)."""
    params = FrameParams()
    geom = calculate_geometry(params)
    ang = math.radians(params.head_tube_angle_deg)
    trail = (
        params.wheel_radius_mm * math.cos(ang) - params.fork_offset_mm
    ) / math.sin(ang)
    assert 45.0 < trail < 60.0
    # O eixo dianteiro fica atrás da interseção do eixo de direção com o solo
    ground_y = params.bb_drop_mm - params.wheel_radius_mm
    crown = geom.fork_crown
    # reta do eixo de direção passando pela coroa
    t = (ground_y - crown.y) / (-math.sin(ang))
    axis_ground_x = crown.x + t * math.cos(ang)
    assert 40.0 < axis_ground_x - geom.front_axle.x < 70.0


def test_todos_segmentos_presentes() -> None:
    """Todos os segmentos do quadro, incluindo o offset do garfo, devem existir."""
    geom = calculate_geometry(FrameParams())
    segs = segments(geom)
    expected = {
        "seat_tube", "top_tube", "head_tube", "down_tube",
        "chainstay", "seat_stay", "fork", "fork_offset",
    }
    assert set(segs.keys()) == expected


def test_segmentos_tem_pontos_validos() -> None:
    """Cada segmento deve ter dois pontos distintos e comprimento realista."""
    geom = calculate_geometry(FrameParams())
    segs = segments(geom)
    for name, (p1, p2) in segs.items():
        assert p1 != p2, f"Segmento {name} tem pontos iguais"
        assert isinstance(p1.x, float) and isinstance(p1.y, float)
        assert isinstance(p2.x, float) and isinstance(p2.y, float)
        length = math.hypot(p2.x - p1.x, p2.y - p1.y)
        min_len = 20.0 if name == "fork_offset" else 50.0
        assert length > min_len, f"Segmento {name} curto demais: {length}"


def test_mudar_parametros_altera_geometria() -> None:
    """Mudar o comprimento do chainstay deve mover o eixo traseiro."""
    p1 = FrameParams(chainstay_length_mm=400.0, bb_drop_mm=70.0)
    p2 = FrameParams(chainstay_length_mm=450.0, bb_drop_mm=70.0)
    g1 = calculate_geometry(p1)
    g2 = calculate_geometry(p2)
    assert g2.rear_axle.x < g1.rear_axle.x  # mais longo = mais para trás


def test_fork_offset_move_eixo_dianteiro() -> None:
    """Aumentar o offset do garfo deve mover o eixo dianteiro para frente."""
    p1 = FrameParams(fork_offset_mm=40.0, fork_length_mm=390.0)
    p2 = FrameParams(fork_offset_mm=60.0, fork_length_mm=390.0)
    g1 = calculate_geometry(p1)
    g2 = calculate_geometry(p2)
    assert g2.front_axle.x > g1.front_axle.x
    # O eixo continua na altura das rodas
    assert abs(g2.front_axle.y - 70.0) < 1e-6


def test_garfo_paralelo_ao_tubo_de_direcao() -> None:
    """O garfo (coroa → fim do eixo de direção) deve ser paralelo à direção.

    O offset (rake) fica no dropout, perpendicular ao eixo de direção, e não
    inclina o garfo em relação ao tubo de direção.
    """
    for head_angle, offset in [(72.5, 50.0), (64.0, 44.0), (74.0, 32.0), (70.0, 80.0)]:
        params = FrameParams(
            head_tube_angle_deg=head_angle,
            fork_offset_mm=offset,
            fork_length_mm=390.0,
        )
        geom = calculate_geometry(params)
        segs = segments(geom)
        crown, axis_end = segs["fork"]
        ht_top, ht_base = segs["head_tube"]
        ang = math.radians(params.head_tube_angle_deg)

        # O garfo coincide com o eixo de direção (crown = HT_base).
        assert crown.x == ht_base.x and crown.y == ht_base.y

        # Direção do garfo = direção do tubo de direção = head_tube_angle.
        fork_len = math.hypot(axis_end.x - crown.x, axis_end.y - crown.y)
        ht_len = math.hypot(ht_base.x - ht_top.x, ht_base.y - ht_top.y)
        assert fork_len == pytest.approx(params.fork_length_mm)
        assert ht_len == pytest.approx(params.head_tube_length_mm)
        assert (axis_end.x - crown.x) / fork_len == pytest.approx(math.cos(ang))
        assert (axis_end.y - crown.y) / fork_len == pytest.approx(-math.sin(ang))
        assert (ht_base.x - ht_top.x) / ht_len == pytest.approx(math.cos(ang))
        assert (ht_base.y - ht_top.y) / ht_len == pytest.approx(-math.sin(ang))

        # Offset perpendicular no fim do garfo, ligando ao eixo dianteiro.
        foot, axle = segs["fork_offset"]
        assert foot == axis_end
        assert axle == geom.front_axle
        ox, oy = axle.x - foot.x, axle.y - foot.y
        assert math.hypot(ox, oy) == pytest.approx(params.fork_offset_mm)
        dot = ox * math.cos(ang) + oy * (-math.sin(ang))
        assert dot == pytest.approx(0.0, abs=1e-9)
        assert ox > 0  # offset avança o eixo dianteiro
        assert geom.fork_axis_end == axis_end


def test_linha_imaginaria_paralela_a_direcao_pelo_eixo_dianteiro() -> None:
    """Linha auxiliar passa pelo eixo dianteiro e é paralela à direção/garfo.

    Vai do solo (altura do pneu) até a altura da coroa do garfo.
    """
    from bicicad.geometry import axle_steering_line

    params = FrameParams()
    geom = calculate_geometry(params)
    p1, p2 = axle_steering_line(geom)

    ground_y = params.bb_drop_mm - params.wheel_radius_mm
    assert min(p1.y, p2.y) == pytest.approx(ground_y)
    assert max(p1.y, p2.y) == pytest.approx(geom.fork_crown.y)

    ang = math.radians(params.head_tube_angle_deg)
    ux, uy = math.cos(ang), -math.sin(ang)  # sentido coroa → eixo dianteiro
    dx, dy = p2.x - p1.x, p2.y - p1.y
    length = math.hypot(dx, dy)
    assert abs(dx / length) == pytest.approx(abs(ux))
    assert abs(dy / length) == pytest.approx(abs(uy))
    # paralela ao garfo e ao tubo de direção
    crown, axis_end = segments(geom)["fork"]
    fx, fy = axis_end.x - crown.x, axis_end.y - crown.y
    flen = math.hypot(fx, fy)
    assert abs(dx / length * fy - dy / length * fx) == pytest.approx(0.0, abs=1e-9)
    assert dx / length == pytest.approx(fx / flen)
    assert dy / length == pytest.approx(fy / flen)

    # O eixo dianteiro está sobre a linha e entre as duas pontas.
    axle = geom.front_axle
    cross = (axle.x - p1.x) * dy - (axle.y - p1.y) * dx
    assert cross / length == pytest.approx(0.0, abs=1e-9)
    assert min(p1.x, p2.x) < axle.x < max(p1.x, p2.x)
    assert min(p1.y, p2.y) < axle.y < max(p1.y, p2.y)


def test_chainstay_e_distancia_real_bb_eixo() -> None:
    """chainstay_length_mm é a distância real BB→eixo, não a projeção horizontal."""
    params = FrameParams(chainstay_length_mm=410.0, bb_drop_mm=70.0)
    geom = calculate_geometry(params)
    real_len = math.hypot(geom.rear_axle.x, geom.rear_axle.y)
    assert real_len == pytest.approx(410.0)
    assert geom.rear_axle.y == pytest.approx(70.0)
    assert geom.rear_axle.x == pytest.approx(-math.sqrt(410.0**2 - 70.0**2))
    assert geom.rear_axle.x > -410.0  # projeção horizontal é menor


def test_reach_e_stack_editaveis() -> None:
    """Reach e stack podem ser definidos diretamente como no catálogo do quadro."""
    geom = calculate_geometry(FrameParams(reach_mm=400.0))
    assert geom.head_tube_top.x == pytest.approx(400.0)

    # Stack fixo recalcula o A-C efetivo do garfo para manter eixos nivelados.
    geom2 = calculate_geometry(FrameParams(stack_mm=560.0))
    assert geom2.head_tube_top.y == pytest.approx(560.0)
    assert geom2.front_axle.y == pytest.approx(70.0)
    assert geom2.effective_fork_length_mm != pytest.approx(390.0)
    # O garfo desenhado usa o A-C efetivo e continua paralelo à direção.
    crown, axis_end = segments(geom2)["fork"]
    len_drawn = math.hypot(axis_end.x - crown.x, axis_end.y - crown.y)
    assert len_drawn == pytest.approx(geom2.effective_fork_length_mm)


def test_metricas_de_geometria_do_catalogo() -> None:
    """Cotas calculadas: ETT, ângulo do tubo superior, wheelbase, trail, standover."""
    from bicicad.geometry import geometry_metrics

    params = FrameParams(reach_mm=390.0, stack_mm=560.0)
    geom = calculate_geometry(params)
    m = geometry_metrics(geom)
    assert m.stack_mm == pytest.approx(560.0)
    assert m.reach_mm == pytest.approx(390.0)
    ang_s = math.radians(params.seat_tube_angle_deg)
    assert m.ett_mm == pytest.approx(390.0 + 560.0 / math.tan(ang_s))
    assert m.seat_tube_angle_virtual_deg == pytest.approx(params.seat_tube_angle_deg)
    assert m.top_tube_length_mm == pytest.approx(
        math.dist(
            (geom.seat_tube_top.x, geom.seat_tube_top.y),
            (geom.head_tube_top.x, geom.head_tube_top.y),
        )
    )
    assert m.front_center_mm == pytest.approx(geom.front_axle.x)
    assert m.rear_center_mm == pytest.approx(params.chainstay_length_mm)
    assert m.wheelbase_mm == pytest.approx(geom.front_axle.x - geom.rear_axle.x)
    assert m.bb_height_mm == pytest.approx(params.wheel_radius_mm - params.bb_drop_mm)
    assert m.bb_drop_mm == pytest.approx(params.bb_drop_mm)
    ang = math.radians(params.head_tube_angle_deg)
    trail = (params.wheel_radius_mm * math.cos(ang) - params.fork_offset_mm) / math.sin(ang)
    assert m.trail_mm == pytest.approx(trail)
    ground_y = params.bb_drop_mm - params.wheel_radius_mm
    min_top_y = min(geom.seat_tube_top.y, geom.head_tube_top.y)
    assert m.standover_mm == pytest.approx(min_top_y - ground_y)
