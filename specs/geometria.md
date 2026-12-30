# Especificação: Geometria do Quadro (MVP)

## Referência

Todas as medidas em **milímetros**.  
Sistema de coordenadas: origem (0, 0) no centro do movimento central (BB).  
Eixo X positivo para frente (direção do movimento da bicicleta).  
Eixo Y positivo para cima.

## Parâmetros de entrada

| Parâmetro | Símbolo | Unidade | Exemplo | Descrição |
|-----------|---------|---------|---------|-----------|
| Ângulo do canote de selim | `seat_tube_angle` | graus | 73.0 | Ângulo do tubo do selim em relação ao horizontal |
| Ângulo da direção | `head_tube_angle` | graus | 72.5 | Ângulo do tubo de direção em relação ao horizontal |
| Comprimento do tubo do selim | `seat_tube_length` | mm | 520 | Centro do BB até topo do canote |
| Comprimento do tubo de direção | `head_tube_length` | mm | 120 | |
| Comprimento da escória (chainstay) | `chainstay_length` | mm | 410 | BB até eixo da roda traseira |
| Comprimento do garfo | `fork_length` | mm | 390 | Coroa do garfo até eixo dianteiro |
| Offset do garfo | `fork_offset` | mm | 50 | Avanço do eixo dianteiro em relação à direção |
| Queda do BB | `bb_drop` | mm | 70 | Quão abaixo do eixo das rodas fica o BB |
| Raio da roda | `wheel_radius` | mm | 335 | (700c aprox.) |

## Nós calculados (side view)

1. **BB** = (0, 0)
2. **Topo do canote de selim (ST_top)**:
   - x = seat_tube_length × cos(seat_tube_angle)
   - y = seat_tube_length × sin(seat_tube_angle)
3. **Topo do tubo de direção (HT_top)**:
   - x = ST_top.x + top_tube_length (ou calculado pelo reach/stack)
   - y = HT comprimento vertical
4. **Eixo traseiro (rear_axle)**:
   - x = -chainstay_length (para trás)
   - y = -bb_drop
5. **Eixo dianteiro (front_axle)**:
   - x = HT_base.x + fork_offset
   - y = -bb_drop

## Saída SVG

- Camada: quadro (tubos)
- Camada: rodas (círculos)
- Camada: cotas (dimensões)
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
