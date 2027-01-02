# Especificação: Geometria do Quadro (MVP)

> Pilar 1 da base de specs. Índice em [`README.md`](README.md); dados de
> categorias e rodas em [`01-categorias-e-rodas.md`](01-categorias-e-rodas.md).

## Referência

Todas as medidas em **milímetros**.  
Sistema de coordenadas: origem (0, 0) no centro do movimento central (BB).  
Eixo X positivo para frente (direção do movimento da bicicleta).  
Eixo Y positivo para cima.

O eixo das rodas fica **acima** do BB, na altura `Y = bb_drop` (o BB fica
`bb_drop` abaixo da linha dos eixos). O solo fica em
`Y = bb_drop - wheel_radius`.

## Fontes públicas usadas

- **Wikipedia, "Bicycle and motorcycle geometry"**: o ângulo de direção é
  medido da horizontal (90° = vertical); exemplos publicados: estrada
  71,25–74°, pista 72,5–74°, MTB moderno ~62–70° (podendo chegar a 62°).
  Offset de garfo: 40–50 mm em estrada; `trail = (R·cos(Ah) − offset)/sin(Ah)`.
- **Wikipedia, "Bicycle frame"**: roadsters com selim/direção ~66–67°;
  quadros de pista com queda de BB típica de 50–60 mm e selim mais íngreme;
  definições de stack, reach, bottom bracket drop e front center. O tubo do
  selim sobe do BB para trás e o tubo superior inclina para baixo em direção
  ao selim nos quadros compactos.
- **Sheldon Brown, "Tire Sizing" (ISO/ETRTO)**: diâmetro de assento do aro
  (bead seat diameter) — 700C/29" = 622 mm, 650B = 584 mm, 26" = 559 mm,
  24" = 507 mm, 20" = 406 mm. O raio externo do pneu montado é aproximado por
  `BSD/2 + largura do pneu` (a altura da seção é próxima da largura).

### Convenção do ângulo do tubo do selim

O ângulo é medido **da horizontal** no centro do BB, como no mercado:
73° significa que o tubo sobe recuando para trás (para a roda traseira,
lado −X no nosso sistema). Quanto **maior** o ângulo, mais **vertical**
(menos recuo); quanto menor, mais "slack". O topo do tubo fica em
`x = −L·cos(α)`, `y = +L·sin(α)`, portanto sempre atrás do BB.

## Parâmetros de entrada e faixas realistas

As faixas ficam em `PARAM_FIELDS` (`src/bicicad/geometry.py`) e são a fonte
única para validação e para os spinboxes da GUI. Valores fora da faixa ou
combinações que geram geometria irreal são rejeitados (`ValueError`).

| Parâmetro | Símbolo | Unidade | Padrão | Faixa | Descrição |
|-----------|---------|---------|--------|-------|-----------|
| Ângulo do tubo do selim | `seat_tube_angle_deg` | graus | 73.0 | 66.0–79.0 | Da horizontal; topo recua para trás |
| Ângulo da direção | `head_tube_angle_deg` | graus | 72.5 | 62.0–75.0 | Da horizontal; 90° = vertical |
| Comprimento do tubo do selim | `seat_tube_length_mm` | mm | 520 | 400–620 | BB até topo do tubo do selim |
| Comprimento do tubo de direção | `head_tube_length_mm` | mm | 120 | 90–220 | |
| Escora / chainstay | `chainstay_length_mm` | mm | 410 | 320–480 | Distância real BB → eixo traseiro (centro a centro) |
| Reach | `reach_mm` | mm | 380 | 320–520 | Horizontal do BB ao topo do tubo de direção |
| Stack | `stack_mm` | mm | 0 | 0–800 | Altura do topo da direção acima do BB; 0 = derivado do garfo. >0 recalcula o A-C efetivo |
| Comprimento do garfo | `fork_length_mm` | mm | 390 | 320–560 | A-C: projeção coroa → eixo dianteiro ao longo da direção |
| Offset do garfo | `fork_offset_mm` | mm | 50 | 30–80 | Avanço perpendicular do eixo (rake) |
| Queda do BB | `bb_drop_mm` | mm | 70 | −40–85 | Quanto o BB fica abaixo da linha dos eixos; negativo = acima (BMX/20") |
| Raio da roda | `wheel_radius_mm` | mm | 336 | 240–385 | Raio externo do pneu montado |

## Tamanhos de roda (presets ISO/ETRTO)

`WHEEL_PRESETS` combina o aro (BSD) com a largura do pneu; a GUI oferece um
seletor com esses presets. `raio = BSD/2 + largura`.

| Preset | BSD (mm) | Pneu (mm) | Raio (mm) |
|--------|----------|-----------|-----------|
| 700C x 23 | 622 | 23 | 334.0 |
| 700C x 25 (padrão) | 622 | 25 | 336.0 |
| 700C x 28 | 622 | 28 | 339.0 |
| 700C x 32 | 622 | 32 | 343.0 |
| 700C x 35 | 622 | 35 | 346.0 |
| 700C x 40 | 622 | 40 | 351.0 |
| 700C x 50 | 622 | 50 | 361.0 |
| 29 x 2.25 | 622 | 57 | 368.0 |
| 29 x 2.4 | 622 | 61 | 372.0 |
| 650B x 47 | 584 | 47 | 339.0 |
| 27.5 x 2.4 | 584 | 61 | 353.0 |
| 26 x 2.1 | 559 | 53 | 332.5 |
| 24 x 1.95 | 507 | 49.5 | 303.0 |
| 20 x 1.75 | 406 | 44.5 | 247.5 |
| 20 x 2.0 | 406 | 50.8 | 253.8 |

## Invariantes geométricas validadas

- **Trail** entre 35 e 155 mm:
  `trail = (wheel_radius * cos(head_angle) - fork_offset) / sin(head_angle)`
- **Ângulo do tubo superior** (topo do selim → topo da direção) entre −5° e 25°.
- **Altura do BB** (`wheel_radius - bb_drop`) entre 220 e 340 mm.
  Em rodas 20" o BB pode ficar acima da linha dos eixos (`bb_drop < 0`),
  como em BMX e dobráveis.
- **Garfo paralelo à direção**: a lâmina do garfo (`fork`) tem exatamente o
  ângulo do tubo de direção (`head_tube_angle`); o offset (`fork_offset`) é
  perpendicular e aplicado no fim do garfo, sem inclinar a lâmina.
- **Eixos nivelados**: o stack é derivado para que o eixo dianteiro fique
  exatamente em `Y = bb_drop`, igual ao eixo traseiro.
- O canvas e o SVG enquadram o quadro **e as duas rodas** (o canvas refaz o
  enquadramento a cada redimensionamento).

## Nós calculados (side view)

Com `αs = seat_tube_angle`, `αh = head_tube_angle`:

1. **BB** = (0, 0)
2. **Topo do canote de selim (ST_top)**:
   - x = `-seat_tube_length * cos(αs)` (atrás do BB)
   - y = `seat_tube_length * sin(αs)`
3. **Stack** (altura do topo do tubo de direção):
   - se `stack_mm > 0`, usa o valor informado e deriva o A-C efetivo:
     `fork_eff = (stack_mm - bb_drop + fork_offset * cos(αh)) / sin(αh) - head_tube_length`
   - se `stack_mm = 0`, usa o A-C informado:
     `stack = bb_drop + (fork_length + head_tube_length) * sin(αh) - fork_offset * cos(αh)`
4. **Topo do tubo de direção (HT_top)**:
   - x = `reach_mm`
   - y = `stack`
5. **Base do tubo de direção (HT_base)**:
   - x = `HT_top.x + head_tube_length * cos(αh)`
   - y = `HT_top.y - head_tube_length * sin(αh)`
6. **Eixo traseiro (rear_axle)**:
   - `cs_horizontal = sqrt(chainstay_length² - bb_drop²)` (chainstay é a distância real BB → eixo)
   - x = `-cs_horizontal`
   - y = `bb_drop`
7. **Coroa do garfo (fork_crown)** = HT_base
8. **Fim do eixo do garfo (fork_axis_end)**: paralelo ao tubo de direção
   (mesmo ângulo `αh`), com comprimento `fork_eff` (A-C efetivo):
   - x = `fork_crown.x + fork_eff * cos(αh)`
   - y = `fork_crown.y - fork_eff * sin(αh)`
9. **Offset do garfo (fork_offset)**: segmento perpendicular ao eixo de
   direção, aplicado no dropout, de comprimento `fork_offset`:
   - dx = `fork_offset * sin(αh)`
   - dy = `fork_offset * cos(αh)`
10. **Eixo dianteiro (front_axle)** = `fork_axis_end + (dx, dy)`:
   - y = `bb_drop` (eixos sempre nivelados)

## Linha auxiliar do eixo dianteiro

`axle_steering_line(geom)` retorna a linha imaginária paralela ao garfo e ao
tubo de direção que passa pelo centro do eixo dianteiro. Ela vai da altura da
coroa do garfo até o nível do solo (`bb_drop - wheel_radius`), fica deslocada
do eixo de direção pela distância do offset e é desenhada **vermelha e
tracejada** (`AXLE_LINE_COLOR = "#d00000"`, `stroke-dasharray="8 6"`) tanto no
canvas Qt quanto no SVG.

## Bike fit (`bicicad.bikefit`)

Calcula a posição do selim e do guidão a partir das medidas do ciclista:

- **Altura do selim (LeMond)**: `0,883 × entreperna` (BB → referência do
  selim), método padrão.
- **Regra dos 109%**: `selim → eixo do pedal no BDC = 1,09 × entreperna`;
  descontando o pedivela, a altura no BB é `1,09 × entreperna − pedivela`.
- **Posição do selim**: sobre o eixo do tubo do selim, a `saddle_height` do BB;
  o avanço no trilho (`saddle_rail_offset`, ±30 mm) move na horizontal
  mantendo a altura medida a partir do BB.
- **Guidão**: parte do topo do tubo de direção, sobe `spacer_stack` ao longo
  do eixo de direção e avança `stem_length` na direção da mesa. O ângulo da
  mesa é relativo à perpendicular ao tubo de direção (0° = perpendicular,
  −6° = para baixo, +17° = horizontal com direção a 73°).
- **Resultados**: altura do selim, recuo (setback), exposição do canote,
  altura do guidão, drop selim–guidão e alcance selim–guidão.
- **Avisos** (não bloqueiam): canote exposto < 70 mm ou > 350 mm, espaçadores
  > 40 mm.
- **Faixas** (`FIT_FIELDS`): entreperna 650–1000 mm, pedivela 150–200 mm,
  mesa 50–150 mm, ângulo da mesa −25° a +25°, espaçadores 0–60 mm, avanço do
  selim −30 a +30 mm, solado/calçado 0–40 mm, altura total 1400–2100 mm,
  largura dos ombros 320–560 mm, fêmur 0–600 mm (0 = automático), tronco
  0–800 mm (0 = automático), braço 0–900 mm (0 = automático), inclinação do
  selim −6° a +6°, eixo do pedal vs bola −20 a +20 mm.

### Sugestões clássicas (artigo Adriano Leonardi / escola “Onde Pedalar”)

Referência: https://adrianoleonardi.com.br/artigos/bike-fit-como-ajustar-bike/

- **Convenção da entreperna**: o artigo mede com o calçado de pedal. O app
  aceita `inseam_mm` com calçado e um `shoe_stack_mm` opcional (0–40 mm) para
  quem mediu descalço; a entreperna efetiva é `inseam_mm + shoe_stack_mm` e é
  usada em LeMond, 109% e na tabela de pedivela.
- **Tipo de tronco**: razão `altura_total / entreperna_efetiva`; `< 2,0` →
  curto, `2,0–2,2` → proporcional, `> 2,2` → longo.
- **Pedivela sugerido**: tabela clássica `< 74 cm → 170 mm`, `74–86 cm →
  175 mm`, `> 86 cm → 180 mm`; estilo “força” soma 5 mm, “cadência” subtrai
  5 mm (`RidingStyle`). Aviso se o pedivela informado diferir mais de 5 mm.
- **Largura do guidão sugerida**: igual à largura dos ombros (ponto de
  partida; MTB XC costuma usar guidão reto).
- **KOPS clássico (estimativa 2D)**: com o pedivela na horizontal (3h), o
  joelho deve ficar de `1 a 6 cm` atrás do eixo do pedal ou até `1–2 cm` à
  frente. O modelo usa quadril ~80 mm acima do selim, tornozelo ~80 mm acima e
  ~80 mm atrás do eixo do pedal, fêmur `0,266 × altura` (ou informado) e
  tíbia `0,266 × altura`. Fora de `−60 mm` (atrás) a `+20 mm` (à frente),
  gera aviso.
- **Flexão do joelho no BDC**: estimada pelo mesmo modelo; avisos fora de
  20°–42°.
- **Ângulo ombro–tronco/braço**: com tronco `0,30 × altura` e braço
  `0,34 × altura` (ou informados), estima o ângulo entre tronco e braço;
  referência ~90°, avisos fora de 75°–105°.
- **Inclinação do selim**: recomendação `−2° a −1°` (ponta para baixo).
  Avisos para ponta para cima (`> 0°`) ou muito para baixo (`< −4°`).
- **Taquino/pedal**: eixo do pedal alinhado à bola do pé (limite anterior do
  primeiro metatarso); aviso quando `cleat_offset_mm > 0` (eixo avançado).
- **Limitações**: as tabelas e o manequim são heurísticas clássicas de
  orientação, não regras clínicas; o usuário pode sobrescrever os valores.

Presets de ciclista (`RIDER_PRESETS`) preenchem apenas altura, entreperna,
largura dos ombros e comprimento do pé; pedivela, mesa, espaçadores e método
permanecem editáveis. São pontos de partida antropométricos usuais dentro das
faixas de `FIT_FIELDS`, não laudos.

No canvas, no SVG/PDF, no DXF e no 3D (botão **Ciclista**):
- marcadores de bike fit (referência do selim e centro do guidão) em azul
  (`FIT_MARKER_COLOR = "#1f6feb"`);
- silhueta 1:1 do ciclista em `bicicad.rider` (contorno `#0a4c46`, preenchimento
  `#cfe3df`): tronco/pelve, pescoço, cabeça, braços, mãos, coxas, pernas e pés
  como polígonos fechados; quadril, joelho, tornozelo, ombro e guidão são os
  pontos do `FitResult` e cotovelo/cabeça/pé derivam das medidas do ciclista.

## Cotas calculadas (`geometry_metrics`)

`geometry_metrics(geom)` devolve `GeometryMetrics` com:

- `stack_mm` (efetivo), `reach_mm`;
- `ett_mm = reach + stack / tan(αs)` (top tube efetivo até o eixo do selim);
- `seat_tube_angle_virtual_deg` (ângulo do selim que passaria pelo topo da direção);
- `top_tube_length_mm` (distância real selim → topo da direção) e
  `top_tube_angle_deg`;
- `wheelbase_mm = front_axle.x - rear_axle.x`, `front_center_mm = front_axle.x`,
  `rear_center_mm = chainstay_length_mm`;
- `bb_height_mm = wheel_radius - bb_drop`, `bb_drop_mm`;
- `trail_mm`, `fork_effective_length_mm` (A-C efetivo) e `standover_mm`
  (altura do menor ponto entre topo do selim e topo da direção acima do solo).

## Verificações de montagem (`bicicad.checks`)

`check_build(geom, fit)` usa, por padrão, os valores do `FitInput` que gerou o
`fit` (`fork_steerer_length_mm`, `headset_stack_mm`, `stem_clamp_height_mm`,
`seatpost_min_insertion_mm`, `foot_length_mm`, `cleat_offset_mm`,
`spacer_stack_mm`, `crank_length_mm`); todos podem ser sobrescritos por
palavra-chave. Retorna `BuildChecks`:

- **Folga lateral do pneu** (`tire_clearance_mm`): menor distância entre o
  círculo do pneu dianteiro/traseiro e os tubos centralizados no plano
  (raio de tubo estimado: selim 16, inferior 22, superior 16, direção 18 mm),
  menos o raio do pneu. Mínimo 6 mm.
- **Folga pneu–coroa do garfo** (`fork_crown_gap_mm`): `fork_crown.y −
  (front_axle.y + wheel_radius)`. Mínimo 6 mm.
- **Toe overlap** (`toe_overlap_mm`): ponta do pé no pedivela a 3h
  (`crank + 0,35 × foot_length − cleat_offset`) além da borda traseira do
  pneu dianteiro (`front_axle.x − wheel_radius`). Aviso acima de 25 mm.
- **Orçamento do tubo de direção do garfo** (`steerer_required_mm` =
  `head_tube_length + headset_stack + spacer_stack + stem_clamp_height + 5`;
  `steerer_remaining_mm = fork_steerer_length − required`). Avisos: negativo
  (curto), margem < 5 mm para tampa/corte ou sobra > 100 mm (será cortado).
- **Canote** (`seatpost_min_length_mm = exposed_seatpost + min_insertion`):
  avisa se o total necessário excede 400 mm (canote comum) ou se a inserção
  mínima excede a profundidade útil do tubo do selim
  (`seat_tube_length − 40`).
- **Limitações 2D**: escoras, vigas traseiras e lâminas do garfo ficam fora
  do plano do pneu em 3D; a folga lateral delas não é calculada.

## Padrões de montagem (`bicicad.standards`)

`FrameStandards` guarda as escolhas nominais (sem alterar a geometria):
movimento central (`bsa68`, `bsa73`, `bb86`, `pf30`, `t47`), eixo traseiro
(`qr135`, `thru142`, `boost148`, `superboost157`), eixo dianteiro (`qr100`,
`thru100x12`, `thru100x15`, `boost110`), freio (`rim`, `disc_flat_140/160/180`,
`disc_post_160/180`) e caixa de direção (`ec34_44`, `zs44_56`, `is42_52`,
`is41_42`). `validate_standards` rejeita valores desconhecidos indicando o
campo. Padrão: `bsa68`, `boost148`, `boost110`, `disc_flat_160`, `zs44_56`.

## Projeto (`bicicad.project`)

`Project(params, fit, standards)` é serializado em JSON
(`version = 1`) por `save_project` / `load_project`. Na leitura, `params`,
`fit` e `standards` são reconstruídos, validados e campos desconhecidos ou
versão diferente são rejeitados com `ValueError`.

## Interface (tema)

`src/bicicad/gui/theme.py` define a identidade própria do bicicad: fundo
creme `#f6f3ec`, cartões marfim `#fffdf8` com filete `#d5d0c3`, tinta
`#1b2a2f`, texto secundário `#5a6a70`, acento verde-petróleo `#0f665e`
(escuro `#0a4c46`), estados verde `#1f7a4d` / âmbar `#8a5a00` / vermelho
`#b3261e`. Títulos em Caladea (serifa), corpo em Carlito, valores numéricos em
monoespaçada; foco visível em campos e botões; marca `Bicicad CAD`. O painel
esquerdo rolável reúne geometria, padrões de montagem e bike fit; à direita
ficam o desenho técnico e os cartões de cotas e verificações.

## Cotas gráficas e desenho 2D (`bicicad.dimensions`)

`build_dimensions(geom)` devolve as cotas desenhadas no canvas e no SVG:

- **Lineares** (linha de cota + duas setas + texto): `stack`, `reach`, `ett`,
  `wheelbase`, `front_center`, `chainstay` (paralela ao tubo, mesmo
  comprimento real), `bb_drop`, `standover` e `offset`.
- **Angulares** (arco): `seat_angle` no BB (entre a horizontal traseira e o
  eixo do tubo do selim) e `head_angle` na base do tubo de direção.
- **Linha do solo** em `y = bb_drop - wheel_radius`, estendida além dos pneus.

Cores: cotas `#0f665e`, texto `#0a4c46`, solo `#8d938e`. O canvas desenha
tudo como itens `QGraphics*` e oferece zoom (`+`/`−`/`Ctrl`+roda), enquadrar
(`0`) e alternar cotas (`D`, menu **Exibir**). A exportação SVG inclui as
cotas por padrão e aceita `SvgConfig(show_dimensions=False)` para o desenho
limpo (sem textos, cotas e linha do solo).

## Camadas, perfis e detalhes (P1)

- `bicicad.layers.Layers` define as camadas `frame`, `wheels`, `bikefit`,
  `dimensions`, `aux_line`, `ground` e `details`; o canvas e o SVG aplicam
  exatamente o mesmo estado. No SVG cada elemento recebe `data-layer`.
- `TUBE_WIDTHS_MM` dá a espessura visual de cada tubo (selim 16, superior 16,
  direção 18, inferior 22, escora 12, viga 10, garfo 12, offset 8 mm). O tubo
  é desenhado como banda: contorno na cor do quadro + miolo branco.
- `bicicad.details.build_details(geom, fit)` gera silhuetas de canote, selim,
  mesa/guidão, coroa/pedivela/pedal e dropouts/coroa do garfo.
- `PARAM_HIGHLIGHTS` mapeia cada parâmetro do painel para tubos, cotas e/ou
  arcos; o canvas acende esses itens em `HIGHLIGHT_COLOR = #c2410c` quando o
  campo recebe foco (`ParametersPanel.parameter_focused`).

## Exportação 1:1 e comparação (P2)

- **SVG técnico** (padrão) inclui cotas, solo, bike fit, linha auxiliar,
  detalhes e camadas; **SVG limpo** (`SvgConfig(show_dimensions=False,
  layers=Layers(...))`) mostra só quadro/rodas/perfis.
- **PDF 1:1** (`bicicad.pdf_export`): PDF 1.4 vetorial cuja página tem o
  tamanho físico de `SvgConfig.width_mm × height_mm` (MediaBox em pontos =
  mm × 72/25,4). Linhas, círculos/polígonos (Bézier), arcos e textos
  (Helvetica/WinAnsi, acentos latinos) vêm das mesmas primitivas do SVG.
- **DXF 1:1** (`bicicad.dxf_export`): R12 ASCII, `$INSUNITS = 4` (mm),
  coordenadas reais do modelo com origem no BB e Y para cima. Camadas DXF:
  `FRAME` (linhas de centro), `FRAME_OUTLINE` (contorno dos tubos pela
  espessura), `WHEELS`, `DETAILS`, `BIKE_FIT`, `DIMENSIONS` (linhas + textos),
  `AUX_LINE`, `GROUND` e `GHOST`.
- **Comparação** (`bicicad.comparison.compare_frames`): compara stack, reach,
  ETT, ângulo virtual, tubo superior real/ângulo, wheelbase, front/rear
  center, altura/queda do BB, trail, garfo A-C efetivo e standover; devolve
  `DiffRow(label, base, other, delta, unit)`. Na GUI, `set_ghost_params` /
  `compare_with_project` desenham o quadro comparado tracejado
  (`data-layer="ghost"` / camada `ghost` no canvas) e preenchem a tabela.

## Modelo e visualizador 3D

`bicicad.model3d.build_model(geom, fit=None, show_rider=False)` gera uma malha
de faces poligonais em milímetros no referencial X para frente, Y lateral
(esquerda positivo) e Z para cima, a partir dos mesmos nós de
`calculate_geometry`:

- quadro com tubos loftados, caixa de direção (reforços laterais), movimento
  central (shell BSA ~68 mm) e dois pares laterais de escoras (chainstays e
  seatstays);
- garfo com coroa, tubo de direção e duas lâminas laterais afastadas até os
  dropouts dianteiros;
- dropouts como placas laterais com rasgo em U aberto para o eixo (sem face
  no vão), dianteiros e traseiros, na lateral das escoras/lâminas;
- rodas com pneu toroidal, aro, cubo, flanges, eixo passante e 20 raios por
  roda alternando os flanges;
- selim loftado (bico estreito/traseira larga), trilhos, canote, espaçadores,
  mesa, guidão com backsweep/elevação, manoplas e alavancas;
- coroa vazada (aro 84–100 mm), aranha, cassete, pedivelas e pedais;
- manequim 3D opcional (`part="rider"`) com tronco, pelve, cabeça, pescoço,
  braços, mãos, pernas e pés em par lateral, gerado dos mesmos pontos do fit.

`Model3D` expõe `vertices`, `faces` (`Face3D(indices, color, part)`),
`bounds()`, `face_count` e `parts()`. Partes: `frame`, `fork`, `dropout`,
`wheel`, `spoke`, `seatpost`, `saddle`, `handlebar`, `drivetrain` e `rider`
(quando ligado). `build_rider_model(fit)` gera só o ciclista.

`bicicad.gui.view3d.View3D` desenha a malha com `QPainter` em projeção
perspectiva (FOV 35°, câmera em órbita, backface culling, sombreamento
lambertiano e ordenação por profundidade), sem depender de Qt3D/QtQuick3D.
Interação: arrastar = orbitar (yaw/pitch), roda do mouse ou `+`/`−` = zoom,
duplo clique/`R`/`0` = enquadrar; o botão **Ciclista** (checkable) liga/desliga
o manequim 3D preservando órbita e reenquadrando a malha. A janela principal
exibe o 3D na aba **3D** ao lado do **2D técnico**, reconstruindo a malha a
cada mudança de parâmetro ou de bike fit.

## Saída SVG

- Camada: quadro (tubos, inclui lâmina do garfo e offset)
- Camada auxiliar: linha vermelha tracejada paralela à direção pelo eixo dianteiro
- Camada de bike fit (opcional): marcadores do selim e do guidão
- Camada: rodas (círculos)
- Camada: cotas (dimensões) — planejado
- Unidades: mm (viewBox em mm)

## Exemplo de quadro de estrada

```
seat_tube_angle = 73.0°
head_tube_angle = 72.5°
seat_tube_length = 520 mm
head_tube_length = 120 mm
chainstay_length = 410 mm
fork_length = 390 mm
fork_offset = 50 mm
bb_drop = 70 mm
wheel_radius = 336 mm   # 700C x 25 (aro 622 + pneu 25 mm)
```

## Modelos por categoria (`FRAME_PRESETS`)

A GUI traz um combo "Categoria / modelo" que aplica um conjunto completo de
parâmetros validado (`validate_params`). Editar qualquer valor manualmente
volta o combo para "Personalizado".

| Categoria | Modelo | Selim / Direção (°) | Selim / Direção (mm) | CS / Garfo / Offset (mm) | Queda BB (mm) | Roda |
|---|---|---|---|---|---|---|
| Estrada | Estrada corrida | 73,0 / 72,5 | 520 / 120 | 410 / 390 / 50 | 70 | 700C x 25 (336) |
| Estrada | Estrada endurance | 73,5 / 72,0 | 560 / 180 | 420 / 380 / 50 | 75 | 700C x 28 (339) |
| Gravel | Gravel | 73,5 / 71,0 | 540 / 150 | 430 / 400 / 50 | 78 | 700C x 40 (351) |
| MTB | MTB XC 29 | 74,5 / 68,0 | 440 / 100 | 435 / 500 / 44 | 45 | 29 x 2.25 (368) |
| MTB | MTB Trail 29 | 76,0 / 64,0 | 420 / 110 | 435 / 550 / 44 | 40 | 29 x 2.4 (372) |
| MTB | MTB Enduro/DH 27.5 | 76,0 / 63,0 | 410 / 115 | 445 / 560 / 42 | 20 | 27.5 x 2.4 (353) |
| Pista | Pista (track) | 74,5 / 73,5 | 540 / 120 | 390 / 380 / 45 | 55 | 700C x 23 (334) |
| BMX | BMX 20 | 73,0 / 74,0 | 400 / 110 | 340 / 330 / 32 | −36 | 20 x 2.0 (253,8) |
| Urbana | Urbana / cidade | 70,0 / 70,0 | 520 / 160 | 450 / 400 / 50 | 65 | 700C x 35 (346) |
| Dobrável | Dobrável 20 | 73,0 / 70,0 | 420 / 130 | 400 / 330 / 40 | −20 | 20 x 1.75 (247,5) |

Fontes dos valores típicos: Wikipedia "Bicycle and motorcycle geometry" e
"Bicycle frame", BikeCAD, Sheldon Brown (tamanhos ISO/ETRTO).

## Geometrias reais usadas nos testes

- **Estrada (padrão)**: `seat 73° / head 72,5° / selim 520 / direção 120 /
  chainstay 410 / garfo 390 / offset 50 / drop 70 / roda 336 (700C x 25)`.
- **Estrada endurance**: `seat 73,5° / head 72° / selim 560 / direção 180 /
  chainstay 420 / garfo 380 / offset 50 / drop 75 / roda 339 (700C x 28)`.
- **MTB 29" moderno**: `seat 76° / head 64° / selim 420 / direção 110 /
  chainstay 435 / garfo 550 / offset 44 / drop 40 / roda 372 (29 x 2,4)`.
- **Gravel 700 x 40**: `seat 73,5° / head 71° / selim 540 / direção 150 /
  chainstay 430 / garfo 400 / offset 50 / drop 78 / roda 351`.
- **Pista**: `seat 74,5° / head 73,5° / selim 540 / direção 120 /
  chainstay 390 / garfo 380 / offset 45 / drop 55 / reach 390 / roda 334
  (700C x 23)`.
- **BMX 20 x 2.0**: `seat 73° / head 74° / selim 400 / direção 110 /
  chainstay 340 / garfo 330 / offset 32 / drop −36 / roda 253,8`.
- **Dobrável/urbana 20 x 1,75**: `seat 73° / head 70° / selim 420 /
  direção 130 / chainstay 400 / garfo 330 / offset 40 / drop −20 / roda 247,5`.
