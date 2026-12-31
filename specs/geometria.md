# Especificação: Geometria do Quadro (MVP)

## Referência

Todas as medidas em **milímetros**.  
Sistema de coordenadas: origem (0, 0) no centro do movimento central (BB).  
Eixo X positivo para frente (direção do movimento da bicicleta).  
Eixo Y positivo para cima.

O eixo das rodas fica **acima** do BB, na altura `Y = bb_drop` (o BB fica
`bb_drop` abaixo da linha dos eixos). O solo fica em
`Y = bb_drop - wheel_radius`.

## Parâmetros de entrada e faixas realistas

As faixas ficam em `PARAM_FIELDS` (`src/bicicad/geometry.py`) e são a fonte
única para validação e para os spinboxes da GUI. Valores fora da faixa ou
combinações que geram geometria irreal são rejeitados (`ValueError`).

| Parâmetro | Símbolo | Unidade | Padrão | Faixa | Descrição |
|-----------|---------|---------|--------|-------|-----------|
| Ângulo do canote de selim | `seat_tube_angle_deg` | graus | 73.0 | 67.0–79.0 | Ângulo do tubo do selim em relação à horizontal |
| Ângulo da direção | `head_tube_angle_deg` | graus | 72.5 | 62.0–75.0 | Ângulo do tubo de direção em relação à horizontal |
| Comprimento do tubo do selim | `seat_tube_length_mm` | mm | 520 | 400–620 | Centro do BB até topo do canote |
| Comprimento do tubo de direção | `head_tube_length_mm` | mm | 120 | 90–220 | |
| Comprimento da escória (chainstay) | `chainstay_length_mm` | mm | 410 | 380–470 | Distância horizontal BB → eixo traseiro |
| Comprimento do garfo | `fork_length_mm` | mm | 390 | 340–560 | Coroa do garfo até eixo dianteiro, ao longo do eixo de direção |
| Offset do garfo | `fork_offset_mm` | mm | 50 | 30–65 | Avanço perpendicular do eixo dianteiro em relação ao eixo de direção |
| Queda do BB | `bb_drop_mm` | mm | 70 | 20–85 | Quão abaixo do eixo das rodas fica o BB |
| Raio da roda | `wheel_radius_mm` | mm | 335 | 300–380 | (700c aprox.) |

## Invariantes geométricas validadas

- **Trail** entre 35 e 140 mm:
  `trail = (wheel_radius * cos(head_angle) - fork_offset) / sin(head_angle)`
- **Ângulo do tubo superior** entre -5° e 25°.
- **Altura do BB** (`wheel_radius - bb_drop`) entre 190 e 350 mm.
- **Eixos nivelados**: o stack é derivado para que o eixo dianteiro fique
  exatamente em `Y = bb_drop`, igual ao eixo traseiro.

## Nós calculados (side view)

Com `αs = seat_tube_angle`, `αh = head_tube_angle`:

1. **BB** = (0, 0)
2. **Topo do canote de selim (ST_top)**:
   - x = `-seat_tube_length * cos(αs)` (atrás do BB)
   - y = `seat_tube_length * sin(αs)`
3. **Stack** (altura do topo do tubo de direção):
   - `stack = bb_drop + (fork_length + head_tube_length) * sin(αh) - fork_offset * cos(αh)`
4. **Topo do tubo de direção (HT_top)**:
   - x = `REACH_MM` (380 mm no MVP)
   - y = `stack`
5. **Base do tubo de direção (HT_base)**:
   - x = `HT_top.x + head_tube_length * cos(αh)`
   - y = `HT_top.y - head_tube_length * sin(αh)`
6. **Eixo traseiro (rear_axle)**:
   - x = `-chainstay_length`
   - y = `bb_drop`
7. **Coroa do garfo (fork_crown)** = HT_base
8. **Eixo dianteiro (front_axle)**:
   - x = `fork_crown.x + fork_length * cos(αh) + fork_offset * sin(αh)`
   - y = `fork_crown.y - fork_length * sin(αh) + fork_offset * cos(αh)` = `bb_drop`

## Saída SVG

- Camada: quadro (tubos)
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
wheel_radius = 335 mm
```

## Presets realistas usados nos testes

- **Estrada**: padrão acima.
- **MTB**: `seat 76° / head 66° / canote 420 / direção 110 / chainstay 435 /
  garfo 510 / offset 44 / drop 50 / roda 370`.
- **Gravel**: `seat 73.5° / head 71° / canote 540 / direção 150 /
  chainstay 430 / garfo 400 / offset 50 / drop 72 / roda 345`.
- **Pista**: `seat 74.5° / head 73.5° / canote 540 / direção 120 /
  chainstay 390 / garfo 370 / offset 45 / drop 60 / roda 335`.
