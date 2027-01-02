# 03 — Materiais, tubos e fabricação

Pilar de materiais e oficina. Fontes: `Núcleo Geométrico 2D e Equações
Trigonométricas.md` (**NG**) e `Dados Para App De Quadros.pdf` (**DP**) para
propriedades; `Tubos_4130_Medidas_e_Conversoes-v3.xlsx.ods` e o PDF homônimo
(**CAT**) para o catálogo 4130; `The-Paterek-Manual.pdf` (**PM**) para as
práticas clássicas de framebuilding.

## 1. Propriedades de materiais

Valores típicos de referência para estimativas preliminares de massa e seleção
de tubos. Não substituem certificado de material nem ensaio.

| Material | Densidade (g/cm³) | Escoamento / yield (MPa) | Resistência à tração / UTS (MPa) | Módulo E (GPa) | Notas |
|---|---:|---:|---:|---:|---|
| Alumínio 6061-T6 | 2,70 | ~270–290 | 310 | 68,0–68,9 | Requer tratamento térmico T4/T6 após solda |
| Alumínio 6066-T6 | 2,72 | — | 393 | — | Maior resistência para tubos finos |
| Alumínio 7005-T6 | 2,78 | ~290–310 | 350–380 | — | Comum em extrusão/hidroformagem |
| Alumínio 7075-T6 | — | 503 (típico AA) | 572 (típico AA) | 71,7 | Comum em peças CNC/gancheiras; Poisson 0,33 |
| Aço 4130 Cr-Mo | 7,85 | ~360–436 (rec./norm.) | ~560–670 (até ~814 temperado) | — | Equivalente comercial a Reynolds 520/525; 0,30% C |
| Titânio Ti-3Al-2.5V (Grau 9) | — | 483–620 (típ. 530) | 620–750 (típ. 620) | 105 | Alta resistência à corrosão; reparação especializada |

Rigores do material de origem, que a spec mantém:

- Aços proprietários como Reynolds 853/520 ou Columbus Zona **não** têm valores
  exatos de MPa confirmados na documentação consultada; não extrapolar. Para o
  Reynolds 853 registrar apenas a característica funcional citada (versão DZB —
  *Double Zone Butted* — para ATB/29er, podendo reduzir reforços).
- O módulo de elasticidade do aço 4130 e do titânio pode ser obtido em tabela
  de engenharia, mas o material de origem não o fixa; se for usado em cálculo
  de deflexão, registrar a fonte adotada no código.

## 2. Biblioteca de perfis de tubo de aço

Perfis *butted* citados para a biblioteca: `0,8/0,6` (simples), `0,8/0,6/1,0`,
`0,8/0,6/1,2`, `0,75/0,4/0,6`, `0,7/0,5/0,9` e extrafino `0,7/0,4/0,7` (mm) (NG).

Diâmetros externos de catálogo citados: 28,6 mm (1-1/8"), 31,7/31,8 mm
(1-1/4"), 32,7 mm, 34,9 mm (1-3/8", habitual em tubo de selim MTB/ATB) e 35 mm
(NG).

### Catálogo 4130 fornecido (CAT)

- **53 referências** de tubo, **20 diâmetros externos únicos** de 7,94 a
  69,85 mm; paredes de 0,71 a 4,78 mm.
- Frações em polegada com conversão para mm (ex.: 5/16" = 7,94; 1/2" = 12,70;
  1-1/8" = 28,58; 1-3/8" = 34,93; 2" = 50,80; 2-3/4" = 69,85).
- Diâmetros externos presentes (mm): 7,94; 9,53; 11,11; 12,70; 14,29; 15,88;
  19,05; 22,23; 25,0; 25,4; 28,58; 31,75; 34,93; 38,10; 41,28; 44,45; 50,80;
  57,15; 63,50; 69,85.
- Exemplos de pares OD × parede (mm): 12,70 × 0,71/0,89/1,47/3,05; 19,05 ×
  1,24/1,47/1,65/2,11; 25,40 × 1,02/1,24/2,11/2,41/3,05; 31,75 × 1,02/1,47/
  1,60/3,18/3,96; 38,10 × 1,24/1,47/2,41/4,78; 50,80 × 1,24/2,11/2,41/3,05/4,39.
- O diâmetro interno do catálogo é `OD − 2 × parede`, arredondado a 0,01 mm.
- **Preços em R$ por pé e por metro são uma foto datada** de fornecedor
  brasileiro; não são propriedade de engenharia. Se entrarem na BOM, carregam
  data, moeda e origem, e o app não depende deles.

O catálogo HTML do mesmo fornecedor corrobora nomes e dimensões, sem acrescentar
propriedades mecânicas.

### Modelo de dados proposto

```text
TubeProfile
  id, material (ex.: "4130"), od_mm, wall_mm, id_mm (derivado)
  butt: none | [(t_start_mm, length_mm, wall_mm), ...]   # opcional
  source, source_date, price (opcional: valor, moeda, unidade, data, url)
```

Propriedades calculadas por perfil (fórmulas de seção, não dados de catálogo):

- área de parede `A = π/4 × (OD² − ID²)`;
- massa linear `m' = ρ × A` (com coerência de unidades);
- momento de inércia `I = π/64 × (OD⁴ − ID⁴)` e módulo de seção `W = 2I/OD`;
- para tubos butted, segmentar em trechos e somar massa/comprimento.

## 3. Prática clássica de framebuilding (Paterek)

O manual é de 2005/2006 e descreve quadros de aço com luvas/brazagem em uma
época anterior à maioria dos padrões atuais. Serve como **vocabulário e
processo de oficina**, não como limite moderno.

### 3.1 Convenções e geometria clássica

- Medidas **centro a centro**; o quadro é decomposto em triângulos retângulos
  para aplicar Pitágoras (PM §Frame Geometry).
- **Comprimento do tubo do selim** por entreperna:
  `D = A − (B + C)`, `ST = D / sin(E)`, onde `A` = entreperna (cm), `B` = altura
  do BB (cm), `C` = folga do cavalo (4 cm touring, 6 cm corrida), `E` = ângulo
  do tubo do selim.
- **Garfo e direção:** HTA típica 70–75°; menos de 70° para off-road/touring,
  73° uso geral, 74–75° corrida. Mais rake → conforto/touring; menos rake →
  resposta/esportividade. Trail de conforto clássico: **50–70 mm** (700C/27").
- **ST:** faixa clássica 72–74°, 73° média; 1 cm no trilho ≈ 1° de STA;
  ângulos fora da faixa só por anatomia.
- **Front center:** ideal ~580 mm; sobreposição de pé de 2–3 cm em quadros
  pequenos não é crítica, ausência é preferível; distribuição de peso ~55%
  traseira / 45% dianteira.
- **BB drop:** 50–80 mm (mais comum 55–75 mm); BB alto para corrida/pista,
  baixo para touring.
- **Chainstay:** 400–470 mm; curto para corrida/agilidade, longo para touring,
  conforto, para-lamas e relação ampla.
- **Tubo superior:** ângulo ~0° (horizontal) no quadro clássico.
- **Caixa de direção:** stack total típico 40 mm, sendo 14 mm a parte inferior;
  alterar o stack muda a altura do tubo de direção e pode mudar a HTA (~1/4°
  para 3–4 mm).
- **Top tube clássico por seat tube (cm)** (tabela do manual, faixa ±1 cm
  aceitável): ST 49,5 → TT 51,5; 51 → 52,7; 52 → 53,8; 53 → 54,3; 54 → 54,7;
  55 → 55,4; 56 → 56,1; 57 → 56,7; 58 → 57,3; 59 → 57,9; 60 → 58,5; 61 → 59,1;
  62 → 59,5; 63 → 60,1; 64 → 60,5; 65+ → 60,8.
- **Mesa/guidão:** ponto de partida `(torso + braço) / 2,3`; método do cúbito
  (distância cotovelo–ponta dos dedos); ponta do dedo médio 0–25 mm atrás da
  face traseira do guidão. Ajuste do joelho sobre o eixo do pedal na posição
  horizontal (equivalente ao KOPS).
- **Folga de pneu** entre pneu e coroa/ponte; folga grande admite para-lamas e
  pneus de expedição; folga pequena restringe freios de alcance curto.

### 3.2 Construção, brazagem e alinhamento

- Premissas do autor: juntas brazadas com prata superiores às de latão; ajuste
  a frio (*cold setting*) é necessário para bom alinhamento; luvas fundidas
  (*investment cast*) são superiores às estampadas; tubos butted são superiores
  aos de parede constante. São **opiniões do manual**, não regras do bicicad.
- Junções: com luvas ou sem luvas (*lugless*); filete externo grande/pequeno,
  filete interno, interno-externo; o material a junta é introduzido por
  capilaridade. O manual detalha sequência de pré-aquecimento, brazagem e
  limpeza; não é necessário reproduzir a sequência aqui.
- **Miter** (corte em sela) é a base do encaixe entre tubos; a qualidade do
  miter determina o ângulo e a folga da junta. O manual mostra o miter ideal e
  o acabado; o bicicad deve gerar **moldes de corte 1:1** para tubos redondos
  em interseção (ver §4).
- **Alinhamento:** o manual insiste que não se deve limar o rasgo da gancheira
  para corrigir alinhamento; o garfo é montado com roda de referência, sem
  forçar, e conferido em gabarito; a traseira é ajustada a frio no conjunto
  (gancheiras, escoras) com verificações de centralização do aro, paralelismo
  e largura OLD. A montagem final inclui faceamento de caixa de direção/BB e
  conferência de roscas.
- Ganchos, pontes e acessórios: pontes de escora, ponte de freio, suportes de
  garrafa, alavancas, cantilever, bagageiro, low-rider, guias de cabo, batentes
  de cabo, pump pegs, clamp de trocador, suporte de câmbio dianteiro, hanger,
  guias de BB, batentes de alavanca, passantes de para-lama, reforços e
  embelezamentos. O bicicad pode tratar acessórios como biblioteca de
  **braze-ons** posicionados em coordenadas paramétricas.
- Dropouts: estrada padrão, verticais, pista/carga traseira, dianteiros;
  fixação por brazagem simples, inserção cilíndrica ou split cylinder.
- Tubos: down tube, top tube, seat tube, head tube, steering column, fork
  blades, chainstays, seatstays, pontes e pontas; o manual traz tabelas
  comparativas de tubos e acessórios.

### 3.3 O que isso vira no produto

1. Regras de aviso clássicas (trail 50–70 mm para estrada clássica, etc.)
   separadas das faixas globais — nunca endurecer geometrias modernas.
2. Biblioteca de tubos com OD/parede/material, para massa, seção e BOM.
3. Saídas de oficina: lista de corte, **moldes de miter** em PDF/SVG 1:1,
   posicionamento de braze-ons, cotas de alinhamento e gabaritos.
4. Checklist de fabricação (documento de referência), sem transformar o app em
   simulador de brazagem.

## 4. Moldes de miter (requisito proposto)

Para dois tubos cilíndricos de diâmetros e ângulo de interseção conhecidos, a
curva de interseção é uma sinusóide alongada no desenvolvimento da superfície
do tubo cortado. O molde 1:1 deve trazer:

- identificação dos dois tubos (OD, parede, material, comprimento e eixo);
- linha de centro e referência de orientação (topo/baixo, frente/trás);
- curva de corte em escala 1:1, com “comprimento de sela” máximo/mínimo;
- versão PDF vetorial (impressão 1:1) e SVG/DXF para corte.

Não há implementação no código. A fórmula fica para o épico de fabricação em
[`06-arquitetura-e-produto.md`](06-arquitetura-e-produto.md).

## 5. Requisitos

| ID | Requisito | Estado |
|---|---|---|
| R-TUB-01 | Catálogo de materiais e tubos em módulo de dados, validado e testado | **proposto** |
| R-TUB-02 | Conversão pol ↔ mm exata (fração ou decimal) e ID derivado de OD − 2·parede | **proposto** |
| R-TUB-03 | Perfil de tubo com *butting* opcional; massa, área e inércia calculadas de OD/parede/material | **proposto** |
| R-TUB-04 | Preço é campo opcional com moeda e data; nunca altera cálculo estrutural | **proposto** |
| R-TUB-05 | Avisos clássicos (trail 50–70 mm para estrada clássica, HTA 70–75°) separados das faixas globais | **proposto** |
| R-TUB-06 | BOM por quadro com lista de tubos, comprimentos, material, massa estimada e padrões | **proposto** |
| R-TUB-07 | Molde de miter 1:1 em PDF/SVG/DXF por junção | **proposto** |
| R-TUB-08 | Biblioteca de braze-ons posicionáveis e checklist de alinhamento/fabricação | **proposto** |
| R-TUB-09 | Dados proprietários não confirmados ficam de fora de regras bloqueantes e são marcados como referência | **feito** (política adotada) |

## 6. Critérios de aceite

- Teste de catálogo: 53 linhas lidas, 20 ODs únicos, todas com `id_mm = OD − 2·parede`
  (tolerância 0,01 mm) e nenhuma parede ≥ OD/2.
- Teste de massa: tubo 4130 de 28,58 × 1,47 mm tem massa linear coerente com
  `ρ·A` (aço 7,85 g/cm³) dentro de 0,5%.
- Teste de butting: soma dos trechos confere com o comprimento total do tubo.
- Teste de preço: remover ou alterar o preço não muda massa, seção nem validação.
- Teste de miter (quando existir): junção de dois tubos a 90° gera curva cujo
  ponto de sela máximo corresponde à geometria analítica; PDF tem página em
  tamanho físico 1:1.

## 7. Limitações

- O manual Paterek não valida resistência estrutural nem substitui a norma
  ABNT/ISO; o bicicad não faz FEA de tubos nesta base.
- As propriedades de materiais são valores típicos de literatura secundária.
- O catálogo 4130 tem fins de compra/estimativa; disponibilidade e preço mudam.
