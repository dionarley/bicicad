# 02 — Padrões de montagem e interfaces mecânicas

Este pilar transforma o catálogo de interfaces do material de origem em dados
de referência e regras de compatibilidade. Fonte principal: `Núcleo Geométrico
2D e Equações Trigonométricas.md` (**NG**) e `Dados Para App De Quadros.pdf`
(**DP**); as citações originais estão nesses arquivos.

Estado no código: `src/bicicad/standards.py` guarda apenas a **escolha nominal**
(`bb`, `axle_rear`, `axle_front`, `brake`, `headset`) e valida o nome. As cotas
abaixo ainda não alteram a geometria, o desenho nem as verificações.

## 1. Movimento central (bottom bracket)

| Padrão | Tipo | Diâmetro interno / rosca | Largura da caixa (mm) | Observações |
|---|---|---|---:|---|
| BSA (inglês/ISO) | Roscado | 1.37" × 24 TPI (~34,8 mm) | 68 (estrada), 73 (MTB), 83 (DH), 100 (fat) | Lado da transmissão com rosca esquerda |
| Italiano (ITA) | Roscado | 36 mm × 24 TPI | 70 | Quadros clássicos; raro em modelos novos |
| T47 externo/interno | Roscado | M47 × 1.0 mm | 68 / 73 (ext.); 77 (T47A); 85,5 / 86,5 (int.) | Combina diâmetro amplo de press-fit com rosca |
| BB86 / BB92 | Press-fit | Ø 41 mm liso | 86,5 (estrada), 89,5–92 (MTB) | Para eixos de 24 mm |
| BB30 / BB30A | Press-fit | Ø 42 mm liso | 68 (estrada), 73 (MTB / BB30A) | Rolamentos prensados direto no quadro |
| PF30 / PF30A | Press-fit | Ø 46 mm liso | 68 (estrada), 73 (MTB / PF30A) | Rolamentos em copos; tolerância crítica |
| BB386EVO | Press-fit | Ø 46 mm liso | 86,5 | Diâmetro PF30 com largura BB86 |
| BBright | Press-fit | Ø 46 mm liso | 79 (assimétrico) | Geometria assimétrica |
| Trek BB90 / BB95 | Press-fit | Ø 37 mm liso | 90,5 / 95,5 | Legado em carbono |

### Movimento central específico de BMX

| Padrão | Diâmetro interno da caixa (mm) | Roscado? | Montagem / largura | Eixos comuns (spindle) |
|---|---|---|---:|---|
| American | 51,3–51,5 | Copos podem rosquear | Rolamentos em copos; 68 mm típico | 19 / 22 mm |
| Mid | 41,275–41,3 | Não | Prensado direto (padrão dominante) | 19 / 22 / 24 mm |
| Spanish | 37 | Não | Prensado direto; rolamento 9 mm vs 11 mm do Mid | 19 / 22 mm |
| Euro | 1.37" × 24 TPI (~34,8 mm) | Sim (BSA) | Copos roscados; 68 (BMX) / 73 (DJ e MTB) | 19 / 22 / 24 mm |

`standards.py` já oferece `bsa68`, `bsa73`, `bb86`, `pf30`, `t47`. Faltam ITA,
BB92, BB30/BB30A, PF30A, BB386EVO, BBright, BB90/95, BSA 83/100 e os quatro
padrões BMX.

## 2. Caixa de direção — S.H.I.S.

S.H.I.S. identifica tipo de caixa (`EC` = copo externo, `ZS` = zero stack
semi-integrada, `IS` = integrada), o diâmetro interno nominal do tubo e o
assento na coluna do garfo (*crown race*: 30,0 mm para 1-1/8", 33,0 mm para
1-1/4", 39,8 ≈ /40 para 1.5").

| Código | Tipo | Ø interno do tubo (mm) | Tolerância / Ø rolamento | Aplicação típica |
|---|---|---|---|---|
| EC34 | External Cup | 34,0 | 33,9–34,0 mm | Coluna reta 1-1/8" (EC34/28.6 \| EC34/30) |
| EC44 | External Cup | 44,0 | — | Adapta tubo reto de 44 mm a garfo cônico 1.5" (EC44/40) |
| ZS44 | Zero Stack | 44,0 | 43,95–44,00 mm (rol. 41,0/41,8) | Superior mais comum em MTB moderna |
| ZS56 | Zero Stack | 56,0 | Rol. 51,8/52,0 mm | Inferior MTB cônico (par com ZS44/28.6) |
| IS41 | Integrated | 41,1–41,2 | Rol. 41,0 mm (36° × 45°) | Superior; **incompatível** com IS42 |
| IS42 | Integrated | 42,0 | 41,95–42,05 mm (rol. 41,8 mm) | Padrão Campagnolo; estrada/MTB |
| IS47 | Integrated | 47,0 | 47,0–47,1 mm (rol. 46,8–46,9) | Inferior 1-1/4" (/33) estrada/gravel |
| IS49 | Integrated | 49,1–49,2 | — | Inferior 1-3/8" integrado |
| IS52 | Integrated | 52,1 | 52,05–52,15 mm (rol. 51,8–52,0) | Inferior 1.5" (/40) e roteamento interno (ICR) |

Regra crítica: o **ângulo de contato do rolamento** (36° × 45° vs 45° × 45°) não
é permutável mesmo quando o diâmetro coincide (NG).

`standards.py` já oferece `ec34_44`, `zs44_56`, `is42_52`, `is41_42`. Faltam
EC44 isolado, ZS44/ZS56 individuais, IS47, IS49 e a validação de ângulo de
rolamento.

## 3. Eixos (OLD)

| Posição | Padrão | Largura OLD (mm) | Observações |
|---|---|---:|---|
| Dianteira | QR | 100 | Quick-release |
| Dianteira | Thru-axle 12 × 100 | 100 | Estrada / gravel |
| Dianteira | Thru-axle 15 × 100 | 100 | MTB clássica |
| Dianteira | Boost 15 × 110 | 110 | MTB moderna |
| Dianteira | Fat 15 × 150 | 150 | Fat bike |
| Traseira | QR 135 | 135 | Legado / urbano |
| Traseira | Thru-axle 12 × 142 | 142 | Estrada / gravel |
| Traseira | Boost 12 × 148 | 148 | MTB |
| Traseira | Super Boost 12 × 157 | 157 | MTB de curso longo |
| Traseira | Fat 12 × 197 | 197 | Fat bike |

`standards.py` cobre dianteira `qr100`, `thru100x12`, `thru100x15`,
`boost110`; traseira `qr135`, `thru142`, `boost148`, `superboost157`. Faltam
fat 15 × 150 e 12 × 197 e a coerência com a largura do cubo/quadro.

## 4. Freios a disco

| Padrão | Distância entre furos — quadro (mm) | Distância entre furos — garfo (mm) | Requisitos adicionais |
|---|---:|---:|---|
| Flat Mount | 34 | 70 | Suportes F0/F20 e FD0/FD20; típico de estrada/gravel |
| Thru Bolt | — | 34 | Furos atravessam a perna do garfo |
| Post Mount | 74 | 74 | Engajamento de rosca obrigatório de 9–13 mm |
| IS Mount | 51 | 51 | Padrão legado; exige adaptador |

O seletor atual (`rim`, `disc_flat_140/160/180`, `disc_post_160/180`) é só
nominal: não posiciona pinça, não verifica rotor nem engajamento de rosca.

## 5. Gancheira traseira — SRAM UDH / Full Mount

Requisitos de interface (NG/DP, com base em documentação SRAM):

- Eixo passante compatível: rosca **M12 × 1.0** com **12,7 mm** de comprimento
  roscado.
- Parafuso da gancheira: **rosca esquerda** (*reverse thread*), anilha
  específica do quadro, torque de aperto **25 N·m**, **sem lubrificante** na
  rosca da gancheira ou do parafuso.
- As duas faces das gancheiras não são simétricas por causa da espessura da
  UDH: deslocamento da ordem de **~3,5 mm** do lado da transmissão. As escoras
  devem ser calculadas a partir da **face interna** da gancheira.
- Transmissões SRAM de MTB: **chainstay mínimo 425 mm** e crescimento máximo
  da escora de **27 mm** ao longo do curso.
- Tolerâncias gerais da especificação UDH/Full Mount (Rev. G, ASME Y14.5-2009)
  para desenhos 2D: ±0,1 mm (0,5–6 mm), ±0,2 mm (6–30 mm), ±0,3 mm
  (30–120 mm), ±0,5 mm (120–400 mm) e ±2° para ângulos não tolerados.

Atenção: os valores de UDH são de aplicação em MTB/gravel modernos; o bicicad
deve tratá-los como um **padrão opcional** (não obrigatório para BMX, pista,
estrada clássica).

## 6. Roteamento interno de cabos

Diretrizes SRAM citadas no material para verificação geométrica simples:

- raio mínimo de curvatura **50 mm**;
- ângulo total acumulado máximo **500°**;
- evitar curvas em “S” de raio apertado e pontos de esmagamento;
- conduíte contínuo sem compressão, terminal com diâmetro **5,7 (+0,1) mm**.

Não há modelo de roteamento no código; a verificação futura pode ser uma
checagem de caminho (polyline de cabos) contra esses limites.

## 7. Requisitos

| ID | Requisito | Estado |
|---|---|---|
| R-STD-01 | Padrões são opções validadas; valor desconhecido rejeitado com campo e opções válidas | **feito** |
| R-STD-02 | Cada opção tem cotas estruturadas (tipo, diâmetro, rosca, largura, eixo, furo), não só rótulo | **proposto** |
| R-STD-03 | Catálogo inclui todos os BBs (estrada/MTB/BMX), S.H.I.S., eixos, freios e UDH | **proposto** |
| R-STD-04 | Incompatibilidades conhecidas geram erro/aviso (ex.: IS41 × IS42; eixo × OLD; freio × furação) | **proposto** |
| R-STD-05 | Escolha de padrão afeta a geometria/desenho quando aplicável (caixa do BB, tubo de direção, dropout, furação) | **proposto** |
| R-STD-06 | UDH opcional: ativa verificação de M12 × 1.0, 12,7 mm, assimetria ~3,5 mm, CS ≥ 425 mm e crescimento ≤ 27 mm | **proposto** |
| R-STD-07 | Roteamento interno verifica raio ≥ 50 mm, ângulo acumulado ≤ 500° e terminal 5,7 (+0,1) mm | **proposto** |
| R-STD-08 | Padrão selecionado entra no projeto JSON e na BOM | **parcial** (entra no projeto JSON; BOM não existe) |

## 8. Critérios de aceite

- `validate_standards` rejeita padrões desconhecidos e combinações
  explicitamente incompatíveis, sem alterar a geometria.
- Teste de tabela: todos os códigos de BB, S.H.I.S., eixo, freio e UDH têm
  campos obrigatórios preenchidos (nenhum `None` silencioso onde a fonte exige
  valor).
- Teste de coerência: selecionar `boost110` dianteiro e `boost148` traseiro é
  válido; `thru100x15` com cubo de 142 mm é rejeitado.
- Teste UDH: um quadro com CS 420 mm gera aviso/erro de CS mínimo quando UDH
  está ativo; com CS 430 mm passa.
- Teste de desenho: caixa de direção e BB refletem o padrão escolhido em 2D e
  3D quando o desenho paramétrico for ligado ao catálogo.

## 9. Limitações

- As tabelas do material são compilações secundárias; a especificação UDH
  original (SRAM Rev. G) é a fonte primária recomendada para qualquer número
  que vire regra de fabricação.
- Engajamento de rosca de freio (9–13 mm) e torque de 25 N·m são dados de
  montagem; o CAD não simula aperto.
- Não há, ainda, biblioteca de componentes (cubos, freios, caixas, espigas)
  para escolher peça real — apenas o padrão nominal.
