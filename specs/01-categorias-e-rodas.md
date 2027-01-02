# 01 — Categorias, rodas e referências geométricas

Complementa [`geometria.md`](geometria.md): aqui ficam os dados de referência
para escolher categoria, tamanho de roda e tamanho de quadro.

Fontes principais: `Núcleo Geométrico 2D e Equações Trigonométricas.md`
(citado como **NG**), `Dados Para App De Quadros.pdf` (**DP**), e
`Research Report BMX.md` (**RB**). Os números são de compilações secundárias;
antes de virar preset comercial, confirmar na ficha do fabricante.

## 1. Roda e pneu: BSD é a chave

Denominações em polegadas (“16”, “20”, “26”, “29”) agrupam aros incompatíveis.
O bicicad indexa roda por **BSD** (*Bead Seat Diameter*, ETRTO/ISO 5775). O
código ETRTO tem a forma `largura-BSD` (ex.: `57-622`) e a largura do pneu deve
ficar tipicamente entre **1,4× e 2,4×** a largura interna do aro (NG §Padrões
de Rodas).

Raio externo adotado no app: `r = BSD/2 + largura_do_pneu`. A tabela abaixo
traz o raio efetivo de referência do material de origem (metade do diâmetro
externo estimado); diferenças de alguns milímetros em relação à fórmula são
esperadas porque o pneu montado varia com aro, pressão e perfil.

| Pneu de referência | BSD (mm) | Ø externo est. (mm) | Raio ref. (mm) | Categorias típicas |
|---|---:|---:|---:|---|
| 12 × 1,75 | 203 | 291 | 145,5 | Infantil / balance |
| 16 × 1,75 | 305 | 393 | 196,5 | Infantil / dobráveis |
| 16 × 1,35 (ETRTO 349) | 349 | 419 | 209,5 | Dobráveis (ex.: Brompton) |
| 18 × 1,95 | 355 | 453 | 226,5 | BMX Micro / infantil |
| 20 × 2,40 | 406 | 528 | 264,0 | BMX Freestyle / dobrável 20" |
| 20 × 1,375 (ETRTO 451) | 451 | 521 | 260,5 | BMX Race / mini-velo |
| 24 × 1,75 | 507 | 595 | 297,5 | BMX Cruiser / juvenil |
| 26 × 2,30 | 559 | 675 | 337,5 | Dirt Jump / MTB 26" |
| 26 × 4,00 | 559 | 759 | 379,5 | Fat bike |
| 27,5 / 650B × 47 | 584 | 678 | 339,0 | Gravel 650B |
| 27,5 × 2,40 | 584 | 706 | 353,0 | MTB 27,5" / traseira mullet |
| 27,5+ × 2,80 | 584 | 726 | 363,0 | MTB 27,5+ |
| 700 × 28C | 622 | 678 | 339,0 | Estrada / pista |
| 700 × 45C | 622 | 712 | 356,0 | Gravel 700C |
| 29 × 2,40 | 622 | 744 | 372,0 | MTB 29" XC/Trail/Enduro |
| 29+ × 3,00 | 622 | 774 | 387,0 | Bikepacking / 29+ |

**Estado no código:** `WHEEL_PRESETS` tem 15 combinações (700C × 23/25/28/32/35/
40/50, 29 × 2,25/2,4, 650B × 47, 27,5 × 2,4, 26 × 2,1, 24 × 1,95, 20 × 1,75/2,0).
Faltam 12", 16" 305/349, 18", 20 × 2,40, 20 × 451, 24 × 1,75, 26 × 2,30/4,00,
27,5+ × 2,80, 700 × 45, 29+ × 3,00.

## 2. Faixas geométricas por categoria

Médias de modelos comerciais e faixas de referência compiladas em NG/DP.
`STR = stack / reach`; leitura de postura (estrada): `< 1,45` agressiva,
`1,45–1,50` desportiva, `> 1,55` relaxada/endurance.

| Categoria | Stack (mm) | Reach (mm) | STA (°) | HTA (°) | Trail (mm) | Chainstay (mm) | Altura BB (cm) | Wheelbase (mm) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Estrada race (11) | 552 | 388 | 73,5 | 72,8 | 58 | 410–420 | 26–27 | 993 |
| Estrada aero (5) | 562 | 390 | 73,5 | 73,5 | 57 | 410–420 | 26–27 | 982 |
| Estrada endurance (12) | 580 | 382 | 73,5 | 72,0 | 61 | 410–420 | 26–27 | 1013 |
| Triathlon / TT | — | — | — | 70–72 | — | 400–420 | ~26 | — |
| Cyclocross | — | — | 72–75 | 69–73 | — | 430–440 | 28–29 | — |
| Gravel race (7) | 560 | 395 | 73,8 | 71,5 | 67 | 420–440 | 27–28 | 1033 |
| Gravel adventure (5) | 592 | 388 | 73,5 | 70,7 | 65 | 420–440 | 27–28 | 1042 |
| MTB XC | — | — | 73–75 | 68–69 | — | 420–440 | 29–31 | — |
| MTB Marathon / Trail | — | — | 73–74 | 66–68 | — | 430–440 | 31–33 | — |
| MTB Enduro | — | — | 74–76 | 63–64,5 | — | 440–450 | 33–35 | — |
| MTB Downhill | — | — | 73–78 | 61–63 | — | 440–460 | 35–36 | — |

Observações de projeto:

- **Touring:**escora traseira 450–460 mm evita calcanhar no alforje; BB drop
  acentuado 70–78 mm baixa o centro de gravidade com carga (NG).
- **MTB moderna (29"/mullet):** XC 100–120 mm de curso → HTA 66,0–67,5°;
  Trail 120–150 mm → reach ~435 (S), 455 (M), 480 (L), 505 (XL),
  HTA 64–65,5°, STA efetivo 77–78°, CS 437–450 mm, BB drop 35–42 mm;
  Enduro 160–180 mm → HTA 62,5–64°, STA efetivo 77–79°, reach (L) 480–510 mm,
  CS 445–460 mm, stack ~630–670 mm. Em mullet (29" frente / 27,5" atrás) o BB
  drop dianteiro e traseiro difere (ex.: 35/15 mm) e as escoras costumam
  encurtar um pouco (NG).
- **Sensibilidade:** diferenças de stack < ~10 mm costumam ser absorvidas com
  espaçadores; diferenças > 1° de STA exigem rever o offset do canote para
  preservar a posição relativa ao pedal (NG).

## 3. Geométricas específicas

### 3.1 BMX Freestyle (aro 20", BSD 406)

A ficha BMX usa **polegadas** e indexa o quadro pelo *top tube* efetivo.
Padrões: STA ~71° (69° desloca o BB à frente e encurta a sensação de comprimento);
altura de BB 11,5–12" (~11,7" versátil; mais alto facilita giros e grinds, mais
baixo dá estabilidade); standover 8,2–9,5"; tubo de direção ~4,45–5" (modernos
~5" para reduzir espaçadores); garfo 20" com steerer ~165 mm e A-C ~315 mm
(NG, RB).

| Subcategoria | Top tube (pol.) | HTA (°) | Chainstay (pol.) | Offset do garfo (mm) | Comportamento |
|---|---|---|---|---|---|
| Flatland | — | 75,0–75,5 | — | 0–15 | Frente ultra responsiva para truques estacionários |
| Street | 20,25–20,75 | 75,5–76,0 (até 76,25) | 12,5–13,2 | 15–20 | Direção rápida; *nose manuals* e giros |
| Park | 20,75–21,0 | 74,5–75,5 | 13,2–13,5 | 25–28 (25 comum) | Equilíbrio entre agilidade e controle aéreo |
| Trails / Dirt | 21,0+ | 74,0–75,0 | 13,3–14,4 | 30–35 | Estabilidade em velocidade e transições longas |

Trail calculado para 20 × 2,40" (raio efetivo 264 mm), em mm:

| HTA | Offset 0 | Offset 15 | Offset 25 | Offset 32 |
|---|---:|---:|---:|---:|
| 74,5° | 73,2 | 57,6 | 47,3 | 40,0 |
| 75,0° | 70,7 | 55,2 | 44,9 | 37,6 |
| 75,5° | 68,3 | 52,8 | 42,5 | 35,2 |
| 76,0° | 65,8 | 50,4 | 40,1 | 32,8 |

Movimento central BMX (American, Mid, Spanish, Euro) → ver
[`02-padroes-e-interfaces.md`](02-padroes-e-interfaces.md).

### 3.2 BMX Racing

Prioriza aceleração na largada e estabilidade em alta velocidade: escoras
14,0–15,5" em quadros Pro, HTA típica 74,0–74,5° e BB Euro/BB86/T47 conforme o
fabricante (NG, RB).

| Classe | Altura do piloto (cm) | Top tube (pol.) | Pedivela (mm) | Aro |
|---|---|---|---|---|
| Micro Mini | 90–120 | 15,25–16,5 | 120–145 | 18" ou 20" |
| Mini | 110–135 | 16,75–17,75 | 140–155 | 20" |
| Junior | 120–145 | 18,0–18,75 | 155–165 | 20" |
| Expert | 135–160 | 19,0–19,75 | 165–175 | 20" |
| Expert XL | 145–165 | 20,0–20,5 | 170–175 | 20" |
| Pro | 155–175 | 20,5–20,75 | 175–180 | 20" |
| Pro XL | 165–182 | 21,0–21,25 | 175–180 | 20" |
| Pro XXL | 175–192 | 21,5–21,75 | 180–185 | 20" |
| Pro XXXL | 185+ | 22,0–22,5 | 180–185 | 20" |
| Cruiser | 165+ | 21,5–22,5 | 175–185 | 24" |

Referências citadas em NG/RB: Supercross ENVY (TT 20,5–21,75", CS 15,0–15,2",
HTA 74,5°, STA 70°, BB 11,6") e Chase RSP 5.0 (TT 21,0–21,75", BB 11,5–11,74",
BB86 nos tamanhos maiores, Euro nos menores, caixa cônica 1-1/8"–1,5").

### 3.3 Dirt Jump (26", BSD 559)

Referências Intense DJ, Giant STP 26 e Polygon Trid (garfo 100 mm): HTA 68,5°,
STA 72°, garfo A-C ~476 mm, offset 37 mm, CS 385–395 mm (gancheira horizontal
ajustável), BB drop 25 mm (Giant) ou altura de BB ~327 mm (Polygon), reach
410–416,7 mm, stack 564,3–566 mm, wheelbase 1016–1066 mm. Trail de referência:
93,2 mm (26 × 2,30", raio 337,5 mm, HTA 68,5°, offset 37 mm) (NG, RB).

### 3.4 Pista / fixed gear (700C, BSD 622)

Cinelli Vigorelli Track (A-C 368 mm, rake 45 mm, CS 377 mm, BB drop 50 mm em
todos os tamanhos) (NG):

| Tamanho | Seat tube C-C (mm) | ETT (mm) | Stack (mm) | Reach (mm) | HTL (mm) | HTA (°) | STA (°) | FC (mm) | WB (mm) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| XS (52) | 480 | 500 | 478 | 359 | 95 | 73,0 | 73,5 | 543 | 914 |
| S (55) | 510 | 526 | 497 | 384 | 115 | 73,0 | 74,0 | 572 | 944 |
| M (57) | 530 | 558 | 514 | 410 | 130 | 73,5 | 74,0 | 597 | 968 |
| L (59) | 550 | 587 | 530 | 435 | 145 | 74,0 | 74,0 | 622 | 993 |
| XL (60,5) | 565 | 621 | 545 | 460 | 160 | 74,0 | 73,5 | 651 | 1022 |

Trail de pista (700 × 25C, raio 336 mm), em mm: 73° → 71,4 / 66,1 / 55,7 para
offset 30 / 35 / 45; 73,5° → 68,2 / 63,0 / 52,6; 74° → 65,1 / 59,9 / 49,5;
75° → 59,0 / 53,8 / 43,4.

### 3.5 Estrada e gravel por tamanho

Stack / Reach (mm) de referência (NG, RB):

| Tamanho | Tarmac SL8 (stack/reach) | SL8 HTA/STA (°) | SL8 WB (mm) | Diverge E5 (stack/reach) | Diverge 4 (stack/reach) |
|---|---:|---|---:|---:|---:|
| 44 | 501 / 366 | 70,50 / 75,5 | 970 | 568 / 357 | — |
| 49 | 514 / 375 | 71,75 / 75,5 | 973 | 571 / 365 | 563 / 365 |
| 52 | 527 / 380 | 72,50 / 74,0 | 975 | 577 / 374 | 578 / 374 |
| 54 | 544 / 384 | 73,00 / 74,0 | 978 | 592 / 383 | 592 / 387 |
| 56 | 565 / 395 | 73,50 / 73,5 | 991 | 610 / 392 | 610 / 400 |
| 58 | 591 / 402 | 73,50 / 73,5 | 1006 | 634 / 401 | 634 / 412 |
| 61 | 612 / 408 | 74,00 / 73,0 | 1013 | 659 / 410 | 659 / 425 |
| 64 | — | — | — | 684 / 419 | — |

### 3.6 Cicloturismo (26" vs 700C)

Surly Disc Trucker: 26" nos tamanhos 42–56 cm (A-C 376 mm) e 700C nos tamanhos
56–64 cm (A-C 390 mm), offset 45 mm, eixos 12 × 100 / 12 × 142 mm, pneu máximo
26 × 2,1" ou 700 × 47 mm com para-lamas. Disc Trucker 26" (52 cm): stack 575,5,
reach 374,5, HTA 71,0°, STA 73,5°, HT 185, CS 450, WB 1050. Disc Trucker 700C
(56 cm): stack 613, reach 387,5, HTA 72,0°, STA 73,0°, HT 175, CS 450,
WB 1051 mm (NG).

### 3.7 MTB moderna — exemplo

Santa Cruz Hightower (29", 150 mm traseira / 160 mm dianteira): HTA
64,2°/63,9° (High/Low), offset 44 mm, reach 435 (S) / 460 (M) / 480 (L) /
500 (XL) / 525 (XXL), wheelbase 1206 (S) a 1237 (M) mm na geração atual;
geração anterior stack 625 (S) a 670 (XXL), ETT 573 (S) a 664 (XXL) (NG).

### 3.8 Fat bikes

Padrões: BB **BSA 100 mm**, eixo traseiro **12 × 197 mm**, dianteiro
**15 × 150 mm**, linha de corrente ~73–79 mm, Q-factor mínimo 210–220 mm (NG).
Exemplos:

| Modelo | Roda/pneu máx. | HTA/STA (°) | BB drop (mm) | CS (mm) | Garfo A-C / offset (mm) | Reach (mm) | Stack (mm) |
|---|---|---|---:|---:|---|---:|---:|
| RSD Mayor V5 | 26 × 5,05" / 27,5 × 4,0" | 67,0 / 74,0 (XL 75) | 55 (BB H 330) | 435–450 | 490 rígido | 426–500 | 572–628 |
| Salsa Beargrease 2026 | 27,5 × 4,5" / 26 × 4,8" | 65,6 / 77,0 | 69 (BB H 321) | 446 | 485 / 44 | 425–505 | 583–646 |
| Surly Ice Cream Truck | 26 × 5,0" | 68,0 / 73,0 | 60 | 440 | 483 / 47 | 405–472 | 588–616 |

### 3.9 Dobráveis, holandesas, cargo e infantis

- **Dobrável 16" (ETRTO 349) — Brompton:** WB 1045 mm (pós-2004; antigas 1015),
  HTA 72,8–73°, STA 75°, CS 407–411 mm, BB drop 65–67 mm, BB height 279 mm
  (pneu Marathon Racer); linha G-Line: WB 1165 mm (NG).
- **Dobrável 20" (406/451):** Tern Verge usa aro 451; Dahon Mariner HD usa
  50-406, dobra 76 × 35 × 64 cm, ciclista até 150 kg (NG).
- **Holandesas (Dutch — Gazelle):** Ultimate: HTA 70,5°, STA 71,5° (low-step
  73° em S–L), CS 494 mm, BB drop 55–60, offset 50 (low-step 60), WB
  1125–1161 mm. Arroyo Elite low-step: HTA 68,5°, STA 69,5°, CS 482, BB drop
  60, offset 55, standover 436, WB 1097 (S)–1131 (L). Chamonix C8 (53 cm):
  HTA 70°, STA 72°, CS 450, BB drop 50, stack 577, reach 386, WB 1084 mm (NG).
- **Cargo:** Tern GSD 2025 (longtail 20"/20", tamanho único, total até 210 kg =
  ciclista 130 + bagageiro 100; Turbo Porto ~144 cm de WB, 24" frente / 20"
  atrás). Larry vs Harry Bullitt 2020 (front-loader, traseira 26", tamanho
  único, seat tube C-T 484 mm, TT C-C 539 mm, folga do pedal ao solo 99 mm
  com pedivela 170 mm) (NG).
- **Infantis (Woom):** GO 1 12" (altura 79–102 cm, cavalo 25–37), GO 2 14"
  (94–109 / 41–49), GO 3 16" (104–119 / 49–64), GO 4 20" (114–130 / 56–71),
  EXPLORE 5 24" (124–145 / 67–82), EXPLORE 6 26" (140–165 / 75–95) (NG). Frog
  cobre 18" (47) a 26" (67/73), 4–14 anos (NG).

## 4. Requisitos

| ID | Requisito | Estado |
|---|---|---|
| R-CAT-01 | Presets são pontos de partida editáveis; editar qualquer campo volta para “Personalizado” | **feito** |
| R-CAT-02 | Todo preset passa por `validate_params` e pelas verificações de montagem; nenhum preset atual pode quebrar | **feito** |
| R-CAT-03 | Roda indexada por BSD + largura; nunca só por polegada nominal | **feito** (campo BSD + largura) |
| R-CAT-04 | Tabela de referência por categoria/tamanho separada dos presets aplicáveis, com fonte e estado | **parcial** |
| R-CAT-05 | Exibir polegadas e milímetros para BMX (entrada em pol., cálculo interno em mm) | **proposto** |
| R-CAT-06 | Presets de família de tamanhos (XS–XXL) com progressão documentada e rótulo de tamanho | **proposto** |
| R-CAT-07 | Categorias além das 10 atuais: BMX Race, Dirt Jump, touring, fat, dobrável 349/451, holandesa, cargo, infantil | **proposto** |
| R-CAT-08 | Toda tabela de dados referencia a fonte e a data da coleta | **parcial** |

## 5. Critérios de aceite

- Teste de conversão: toda linha da tabela ETRTO produz `raio = BSD/2 + largura`
  quando a linha usa essa convenção; divergências de arredondamento são
  documentadas e limitadas à tabela de referência.
- Teste de presets: para cada preset novo, `validate_params` passa, `trail` fica
  dentro da faixa global (35–155 mm), `top_tube_angle` dentro de −5–25° e
  `bb_height` dentro de 220–340 mm.
- Teste de unidades: entrada BMX em polegadas converte para mm com fator 25,4 e
  aceita `1/8"` como fração.
- Revisão visual: categorias com geometria fora do padrão clássico (BMX, MTB
  moderna, cargo) exibem avisos coerentes com a categoria, não erros genéricos.

## 6. Lacunas e cuidados

- Os valores de modelos comerciais são **referências históricas do material**;
  não viram alegação de ficha oficial atual.
- O relatório de BMX contém trechos de raciocínio e citações numéricas sem
  contexto; somente as tabelas factuais foram aproveitadas.
- A tabela de ETRTO do material não cobre todos os presets já existentes no
  código (ex.: 700C × 50, 29 × 2,25, 24 × 1,95); a base deve unir as duas
  origens e marcar a procedência de cada linha.
