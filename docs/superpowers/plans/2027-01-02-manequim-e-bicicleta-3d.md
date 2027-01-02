# Manequim 1:1 e Bicicleta 3D — Plano de Implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Substituir as polilinhas do manequim por uma silhueta 1:1 com presets e reconstruir o 3D com garfo, escoras, dropouts e componentes reais.

**Architecture:** Um novo módulo puro `bicicad.rider` gera polígonos da silhueta a partir de `FitResult`; canvas, SVG, PDF e DXF consomem esses polígonos. O `model3d` passa a ter construtores de loft/extrusão e um ciclista opcional. A UI ganha combo de presets no Bike Fit e botão `Ciclista` no 3D.

**Tech Stack:** Python 3.14, PySide6/QPainter, pytest, Flatpak local.

**Spec:** `docs/superpowers/specs/2027-01-02-manequim-e-bicicleta-3d-design.md`

## Global Constraints

- Sem Qt3D/QtQuick3D e sem dependência nova.
- `build_model(geom, fit=None, show_rider=False)` continua compatível.
- Não alterar faixas de validação nem o cálculo de `compute_bike_fit`.
- Toda mudança comportamental guiada por teste que falha antes.
- Smoke do Flatpak precisa terminar em `GUI_VALIDATION_OK` e `SMOKE_OK`.

## Review Focus

- Casos de fit com braço esticado ou medidas extremas: a silhueta não pode gerar NaN,多边形 degenerado ou sair do enquadramento.
- Preset não pode sobrescrever componentes do fit (pedivela, mesa, espaçadores).
- Rasgo do dropout precisa ficar realmente aberto (sem face no vão) e o eixo precisa passar por ele.
- Ciclista no 3D precisa ser opcional e não quebrar `fit=None`.
- `fit=None` não pode quebrar a geração 3D de quadro/garfo/rodas.

---

### Task A1: silhueta 1:1

**Files:** Create `src/bicicad/rider.py`; Test `tests/test_rider.py`.

**Interfaces:** `RiderPart(role: str, points: tuple[Point, ...])`, `RiderSilhouette(parts: tuple[RiderPart, ...])`, `build_rider_silhouette(fit: FitResult) -> RiderSilhouette`; constantes `RIDER_OUTLINE_COLOR = "#0a4c46"`, `RIDER_FILL_COLOR = "#cfe3df"`.

- [ ] Teste: partes obrigatórias `torso, head, upper_arm, forearm, hand, thigh, calf, foot`; o quadril do polígono do tronco/coxa contém/fica a ≤ 1 mm de `(fit.hip_x_mm, fit.hip_y_mm)`; ombro idem; joelho no thigh/calf; tornozelo no calf/foot; mão no hand/forearm; todos os polígonos fechados com ≥ 3 pontos e sem NaN; fit extremo (altura 1400, braço 900) não lança.
- [ ] Rodar e ver falhar por `ModuleNotFoundError`.
- [ ] Implementar cápsulas poligonais (12 pontos), elipse da cabeça, tronco afunilado, pé em polígono; cotovelo por junta de dois elos com elos `0.52*arm` e preferência para baixo.
- [ ] Rodar `pytest tests/test_rider.py -q` → verde.

### Task A2: presets de ciclista

**Files:** Modify `src/bicicad/bikefit.py`; Test `tests/test_rider.py`.

**Interfaces:** `RiderPreset(key, label, rider_height_mm, inseam_mm, shoulder_width_mm, foot_length_mm)`; `RIDER_PRESETS: tuple[RiderPreset, ...]` (5 presets); `apply_rider_preset(fit: FitInput, preset: RiderPreset) -> FitInput` usando `dataclasses.replace`.

- [ ] Teste: 5 presets com chaves únicas; todos dentro das faixas de `FIT_FIELDS`; `apply_rider_preset` preserva `crank_length_mm`, `stem_length_mm`, `spacer_stack_mm` e aplica os quatro campos do ciclista; `compute_bike_fit` funciona em todos.
- [ ] Ver falhar; implementar em `bikefit.py`.
- [ ] Ver verde.

### Task A3: silhueta no canvas, SVG/PDF e DXF

**Files:** Modify `src/bicicad/gui/canvas.py`, `src/bicicad/svg_export.py`, `src/bicicad/dxf_export.py`, `src/bicicad/bikefit_panel.py`, `src/bicicad/gui/bikefit_panel.py`; Tests `tests/test_gui_parameters.py`, `tests/test_export_p2.py`.

**Interfaces:** `BikeFitPanel.preset_combo`; `BikeFitPanel.apply_preset(key: str) -> None`; `_Dxf.polyline(layer, points, closed=True)`.

- [ ] Teste canvas: com `bikefit` ligado há `QGraphicsPolygonItem` com `data(0)=="bikefit"`, `zValue()<0`, preenchimento `RIDER_FILL_COLOR`; 4 linhas antigas somem. Teste painel: `preset_combo` lista `RIDER_PRESETS`; selecionar muda spins e resultado; editar spin volta para “Personalizado”; `set_fit_input` com preset correspondente re-seleciona o combo.
- [ ] Teste SVG: `data-layer="bikefit"` inclui `<polygon>` preenchido; `all_points` inclui a silhueta; PDF contém ops de preenchimento (`f`/`B`).
- [ ] Ver falhar; implementar desenho em duas passadas (contorno grosso + preenchimento) no canvas e SVG, silhueta antes do quadro no SVG, polígonos fechados no DXF, combo de presets e `polyline`.
- [ ] Rodar testes focados e suíte completa → verde.

### Task B1: construtores de malha e quadro construído

**Files:** Modify `src/bicicad/model3d.py`; Test `tests/test_model3d.py`.

**Interfaces:** `_Builder.loft(sections, color, part, closed_caps=True)`, `_Builder.box_between(center, size, color, part, rot_y_deg=0)`, `_Builder.torus(...)` mantido; helpers `_frame_parts(geom, b)`, `_fork_parts(geom, b)`, `_rear_triangle(geom, b)`.

- [ ] Teste: `frame` tem caixa de direção e movimento central (faces com centros próximos a `head_tube_top/base`, `bb`), `fork` tem faces com `|y|>20` (duas lâminas), `frame`/`rear` tem chainstays e seatstays com `|y|>20`; bounds laterais das escoras entre 25 e 80 mm.
- [ ] Ver falhar (hoje tudo tem y=0 fora guidão).
- [ ] Implementar loft de seções circulares/elípticas ao longo de polilinhas, tubos do quadro principais, caixa de direção, BB shell, duas lâminas de garfo e dois pares de escoras.
- [ ] Ver verde.

### Task B2: dropouts com rasgo aberto e rodas completas

**Files:** Modify `src/bicicad/model3d.py`; Test `tests/test_model3d.py`.

**Interfaces:** `_Builder.dropout(center, slot_dir, thickness, height, color, part)` extrudando um perfil 2D em U (placa com rasgo aberto) em Y; `_wheel(geom, b)` com pneu, aro, cubo e raios.

- [ ] Teste: existe `Face3D` com `part=="dropout"`; para cada eixo, nenhum vértice de faces `dropout` cai dentro do retângulo do rasgo (|x-axle.x|<6 e z entre axle.z-28 e axle.z+6, na faixa lateral do dropout); existem faces `spoke` com raio médio entre 20 e `wheel_radius-20`; aro e pneu presentes.
- [ ] Ver falhar; implementar perfil U extrudado (`dropout` na traseira e dianteira) e rodas com 24 raios por roda (cilindros finos), cubo, aro loftado.
- [ ] Ver verde.

### Task B3: componentes com forma

**Files:** Modify `src/bicicad/model3d.py`; Test `tests/test_model3d.py`.

**Interfaces:** `_saddle(b, saddle, axis, tilt_deg)`, `_handlebar(b, geom, fit)`, `_drivetrain(b, fit)`.

- [ ] Teste: selim não é uma caixa única (faces `saddle` com larguras variando e topo não plano), guidão tem largura lateral ≥ 420, pedivela/pedais em `drivetrain`, coroa dentada (mais de 24 faces) e `show_rider=False` não cria `rider`.
- [ ] Ver falhar; implementar selim loftado (bico estreito, traseira larga), guidão em U/levantado com 3 seções, canote, mesa, coroa, dois braços de pedivela e pedais.
- [ ] Ver verde.

### Task B4: ciclista 3D opcional e botão Ciclista

**Files:** Modify `src/bicicad/model3d.py`, `src/bicicad/gui/view3d.py`, `src/bicicad/gui/main_window.py`, `src/bicicad/gui_app.py`; Tests `tests/test_model3d.py`, `tests/test_gui_parameters.py`.

**Interfaces:** `build_model(geom, fit=None, show_rider=False)`; `build_rider_model(fit) -> Model3D` (partes `rider` a partir de cápsulas/elipses 3D); `View3D.show_rider` property e `set_show_rider(bool)`; `View3D.rider_button: QPushButton` checkable.

- [ ] Teste: com `show_rider=True` `parts()` inclui `rider`, bounds sobem até altura ≥ ombro; sem fit não adiciona; `View3D.set_show_rider(True)` reconstrói mantendo yaw/pitch e clique no botão alterna.
- [ ] Ver falhar; implementar `build_rider_model` com cilindros/elipsoides nos mesmos pontos de `rider.py` (ou expor articulações), botão checkable no canto do View3D e reconstrução.
- [ ] Ver verde.

### Task B5: documentação, screenshots e validação final

**Files:** Modify `README.md`, `specs/geometria.md`, `src/bicicad/gui_app.py`.

- [ ] Atualizar README/specs (manequim silhueta, presets, 3D construído, botão Ciclista).
- [ ] Smoke: checar presets, silhueta no canvas (polígonos), `show_rider`, 3D com `face_count` maior e `rider` opcional.
- [ ] `PYTHONPATH=src uv run --no-project --with pytest pytest tests/ -q` → tudo verde (host).
- [ ] `./flatpak-build/build-local.sh` → `GUI_VALIDATION_OK`/`SMOKE_OK`.
- [ ] Testes GUI+modelo no Flatpak → verde.
- [ ] Gerar screenshots 2D e 3D (com e sem ciclista), revisar visualmente.
- [ ] Commit e push.
