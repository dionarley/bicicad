"""Testes do modelo 3D paramétrico (Fase 1)."""

from __future__ import annotations

import math

from bicicad.bikefit import FitInput, compute_bike_fit
from bicicad.geometry import FrameParams, calculate_geometry
from bicicad.model3d import (
    BAR_COLOR,
    CHAINRING_COLOR,
    FRAME_COLOR,
    TIRE_COLOR,
    build_model,
)


def test_modelo_tem_tubos_rodas_e_componentes() -> None:
    params = FrameParams()
    geom = calculate_geometry(params)
    fit = compute_bike_fit(params, FitInput())
    model = build_model(geom, fit)
    assert model.face_count > 500
    assert model.parts() >= {
        "frame",
        "fork",
        "wheel",
        "seatpost",
        "saddle",
        "handlebar",
        "drivetrain",
    }
    colors = {f.color for f in model.faces}
    assert FRAME_COLOR in colors
    assert TIRE_COLOR in colors
    assert BAR_COLOR in colors
    for face in model.faces:
        assert 3 <= len(face.indices) <= 4
        assert all(0 <= i < len(model.vertices) for i in face.indices)


def test_bounds_em_mm_cobrem_rodas_e_largura_do_guidao() -> None:
    params = FrameParams()
    geom = calculate_geometry(params)
    fit = compute_bike_fit(params, FitInput())
    model = build_model(geom, fit)
    low, high = model.bounds()
    r = params.wheel_radius_mm
    # Largura lateral inclui guidão (>= 420 mm) e pedivela.
    assert high[1] - low[1] >= 420.0
    # Altura: do solo até pelo menos o topo da direção.
    ground = params.bb_drop_mm - r
    assert low[2] <= ground + 25.0
    assert high[2] >= geom.head_tube_top.y
    # Comprimento: cobre os dois eixos com pneus.
    assert low[0] <= geom.rear_axle.x - r + 30.0
    assert high[0] >= geom.front_axle.x + r - 30.0


def test_modelo_parametrizado_muda_com_reach() -> None:
    base = build_model(calculate_geometry(FrameParams()))
    other = build_model(calculate_geometry(FrameParams(reach_mm=410.0)))
    assert len(base.vertices) == len(other.vertices)
    assert base.bounds() != other.bounds()
    assert base.vertices != other.vertices


def test_sem_bike_fit_ainda_gera_selim_e_guidao() -> None:
    geom = calculate_geometry(FrameParams())
    model = build_model(geom, None)
    assert {"saddle", "handlebar", "seatpost"} <= model.parts()
    assert model.face_count > 500


def _face_vertices(model, face):
    return [model.vertices[i] for i in face.indices]


def test_quadro_tem_caixa_de_direcao_movimento_central_e_escoras_laterais() -> None:
    geom = calculate_geometry(FrameParams())
    model = build_model(geom, None)
    # Movimento central: faces de quadro com largura lateral de caixa (> 28 mm).
    bb_lateral = [
        v[1]
        for f in model.faces
        if f.part == "frame"
        for v in _face_vertices(model, f)
        if abs(v[0]) < 70.0 and abs(v[2]) < 90.0
    ]
    assert bb_lateral and max(bb_lateral) > 28.0
    assert min(bb_lateral) < -28.0

    # Escoras traseiras: faces laterais (|y| > 20) na região de trás do quadro.
    rear_lateral = [
        f
        for f in model.faces
        if f.part == "frame"
        and all(abs(v[0] - geom.rear_axle.x) < 80.0 or v[0] < -80.0
                for v in _face_vertices(model, f))
        and any(abs(v[1]) > 20.0 for v in _face_vertices(model, f))
    ]
    assert len(rear_lateral) >= 20

    # Garfo: lâminas laterais à frente do tubo de direção.
    front_lateral = [
        f
        for f in model.faces
        if f.part == "fork"
        and all(v[0] > geom.fork_crown.x - 10.0 for v in _face_vertices(model, f))
        and any(abs(v[1]) > 20.0 for v in _face_vertices(model, f))
    ]
    assert len(front_lateral) >= 20


def test_dropouts_tem_rasgo_aberto_para_o_eixo() -> None:
    geom = calculate_geometry(FrameParams())
    model = build_model(geom, None)
    assert "dropout" in model.parts()
    dropout_faces = [f for f in model.faces if f.part == "dropout"]
    assert len(dropout_faces) >= 12
    for axle in (geom.rear_axle, geom.front_axle):
        ax, az = axle.x, axle.y
        near = [
            v
            for f in dropout_faces
            for v in _face_vertices(model, f)
            if abs(v[0] - ax) < 60.0 and abs(v[2] - az) < 80.0
        ]
        assert near, f"sem dropout no eixo {axle}"
        # Material dos dois lados do rasgo.
        assert any(v[0] < ax - 8.0 for v in near)
        assert any(v[0] > ax + 8.0 for v in near)
        # Vão do rasgo aberto para baixo, em volta do eixo: nenhum vértice dentro.
        inside_slot = [
            v
            for v in near
            if abs(v[0] - ax) < 5.0 and az - 26.0 < v[2] < az + 5.0
        ]
        assert inside_slot == [], f"rasgo fechado no eixo {axle}: {inside_slot[:3]}"
        # Nenhuma face atravessa o miolo do rasgo.
        crossing = [
            f
            for f in dropout_faces
            for v in _face_vertices(model, f)
            if abs(v[0] - ax) < 5.0 and az - 26.0 < v[2] < az + 5.0
        ]
        assert crossing == []


def test_rodas_tem_raios_e_eixo_passando_pelos_dropouts() -> None:
    geom = calculate_geometry(FrameParams())
    model = build_model(geom, None)
    assert "spoke" in model.parts()
    spokes = [f for f in model.faces if f.part == "spoke"]
    assert len(spokes) >= 120
    mid_x = (geom.rear_axle.x + geom.front_axle.x) / 2.0
    for axle, side in ((geom.rear_axle, -1.0), (geom.front_axle, 1.0)):
        radii = []
        for f in spokes:
            for v in _face_vertices(model, f):
                if (v[0] - mid_x) * side > 0:
                    radii.append(math.hypot(v[0] - axle.x, v[2] - axle.y))
        # Raios de cada roda ficam entre o cubo e o aro.
        assert len(radii) >= 40
        assert all(18.0 < r < 330.0 for r in radii)
        assert min(radii) < 60.0 and max(radii) > 250.0
    # Eixo dianteiro e traseiro: cilindro metálico atravessa a região dos dropouts.
    wheel_faces = [f for f in model.faces if f.part == "wheel"]
    for axle in (geom.rear_axle, geom.front_axle):
        ys = [
            v[1]
            for f in wheel_faces
            for v in _face_vertices(model, f)
            if abs(v[0] - axle.x) < 8.0
            and abs(v[2] - axle.y) < 8.0
            and abs(v[1]) < 90.0
        ]
        assert ys and max(ys) > 45.0 and min(ys) < -45.0


def test_componentes_tem_forma_de_selim_guidao_e_transmissao() -> None:
    geom = calculate_geometry(FrameParams())
    fit = compute_bike_fit(geom.params, FitInput())
    model = build_model(geom, fit)
    saddle = [f for f in model.faces if f.part == "saddle"]
    assert len(saddle) >= 30
    saddle_ys = [v[1] for f in saddle for v in _face_vertices(model, f)]
    assert max(saddle_ys) - min(saddle_ys) >= 130.0

    handlebar = [f for f in model.faces if f.part == "handlebar"]
    bar_z = fit.bar_y_mm
    assert any(
        abs(v[1]) > 120.0 and v[2] > bar_z + 5.0
        for f in handlebar
        for v in _face_vertices(model, f)
    )

    drivetrain = [f for f in model.faces if f.part == "drivetrain"]
    xs = [v[0] for f in drivetrain for v in _face_vertices(model, f)]
    assert max(xs) > 150.0
    assert min(xs) < -150.0
    # Coroa vazada: faces da cor da coroa não chegam ao centro do movimento.
    ring_radii = [
        math.hypot(v[0], v[2])
        for f in drivetrain
        if f.color == CHAINRING_COLOR
        for v in _face_vertices(model, f)
    ]
    assert ring_radii and min(ring_radii) > 50.0


def test_ciclista_3d_e_opcional_e_acompanha_o_fit() -> None:
    geom = calculate_geometry(FrameParams())
    fit = compute_bike_fit(geom.params, FitInput())
    base = build_model(geom, fit)
    with_rider = build_model(geom, fit, show_rider=True)
    assert "rider" not in base.parts()
    assert "rider" in with_rider.parts()
    assert with_rider.bounds()[1][2] > fit.shoulder_y_mm + 50.0
    assert with_rider.bounds() != base.bounds()
    # Sem fit não há ciclista para desenhar.
    no_fit = build_model(geom, None, show_rider=True)
    assert "rider" not in no_fit.parts()
