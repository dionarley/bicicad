# 04 — Cinemática de suspensão traseira e geometria dinâmica

Pilar de análise planar de suspensão. Fontes: `Núcleo Geométrico 2D e Equações
Trigonométricas.md` (**NG**) e `Dados Para App De Quadros.pdf` (**DP**) para as
grandezas; `bike-kinematics/` (MIT) para o solver, presets e
`docs/revisao-engenharia.md` (**RE**); a captura de linkage fornecida para a
linguagem visual da vista lateral.

Estado no código: o solver já existe em
`src/bicicad/kinematics/solver.py` (adaptado do projeto MIT citeado no
cabeçalho), mas **não** está integrado à GUI, aos presets do bicicad, ao
projeto JSON nem há testes próprios no repositório.

## 1. Modelo de movimento

- Mecanismo **planar** de corpos rígidos: quadro fixo, triângulo traseiro e
  links/roquetes com qualquer número de furos; juntas pinadas entre pontos;
  amortecedor como restrição de distância varrida de extensão→compressão
  (1 grau de liberdade).
- Coordenadas em mm, X para frente, Y para cima, origem no BB.
- Solução por Newton com Jacobiana numérica e continuação a partir da pose de
  referência; varredura do curso com passo adaptativo (1 mm por padrão).
- Não modela damping, atrito de pivôs/buchas, flexão lateral, dinâmica de
  pneu ou análise estrutural.

### Dois referenciais (não misturar)

1. **Referencial do quadro:** quadro fixo; eixo traseiro percorre sua trajetória
   em relação ao quadro. É onde se calculam leverage ratio, anti-squat,
   anti-rise, kickback e curso.
2. **Referencial no solo:** os dois contatos ficam no solo; o quadro translada e
   inclina (pitch `φ`) conforme a compressão traseira e a do garfo; o eixo
   dianteiro desliza ao longo do eixo de direção ao comprimir.

Na extensão, o referencial no solo reproduz exatamente a geometria estática
(`φ = 0`, wheelbase e trail iguais) — teste de sanidade obrigatório (RE).

Pitch de sag (NG/DP): `Δθ = arcsin((Δf − Δr) / WB)`, com `Δf` compressão
dianteira, `Δr` traseira e `WB` entre-eixos. O sinal positivo indica frente
mais baixa.

## 2. Métricas e definições

| Métrica | Definição / uso | Observações |
|---|---|---|
| Curso do amortecedor | Deslocamento imposto ao amortecedor a partir da extensão | 1 g.d.l. |
| Curso da roda (vertical) | Deslocamento vertical do eixo traseiro | Diferencia-se do `pathTravel` |
| `pathTravel` | Comprimento percorrido ao longo da trajetória do eixo traseiro | Acrescentado na revisão (RE); difere mais em trajetórias curvas |
| Leverage ratio (LR) | `Δcurso_roda / Δcurso_amortecedor` (mm/mm) | Instantâneo, varia com o curso |
| Progressão | `(LR_inicial − LR_final) / LR_inicial × 100` | Convenção histórica; ver nota de taxa de roda |
| Progressão da taxa de roda | `(LR_inicial / LR_final)² − 1` | Grandeza que o piloto sente (RE); exibida no painel de sag |
| Taxa de roda | `k_roda = k_mola / LR²` | Relação inversa ao quadrado; não confundir com `k/LR` |
| Anti-squat | % da tendência de compressão traseira por transferência de carga contrabalançada pela tensão da corrente | Perto de 100% no sag equilibra bombeio; > 100% tende a estender |
| Anti-rise | Fenômeno equivalente sob frenagem traseira | Depende da posição da pinça; pinça na seatstay gera tipicamente ~metade do anti-rise de pinça na chainstay |
| Pedal kickback | Rotação do pedivela causada pelo crescimento da corrente | Calculado pelo ramo superior; `kickbackDeg = chainGrowth / r_ring` |
| Crescimento da corrente | Variação do comprimento efetivo da corrente em relação à extensão | Ramo superior |
| Trajetória do eixo | Curva do eixo traseiro ao longo do curso | Exibe ângulo, raio e centro de curvatura |
| Centro instantâneo (IC) | Centro de rotação do triângulo traseiro | Por diferença finita entre poses; nulo perto de `ω ≈ 0` |
| Sag / mola | Força traseira = massa suspensa traseira × g; força no amortecedor = força na roda × LR; mola = força ÷ curso do amortecedor no sag | Modelo linear sem preload; ajuste fino por medição |
| Frequência | `√(taxa_roda / massa_traseira) / 2π` | Estimativa de seleção |
| Forças e taxa de roda | Reações e rigidez para uma mola informada | Bottom-out opcional como rigidez extra na rampa final |
| Centro de gravidade (CoG) | Altura usada em anti-squat/anti-rise | **Parametrizável**; não fixar constante universal |

### Progressão: leitura de projeto

Segundo guias de cinemática citados no material (NG/DP):

- curva **linear** (~0–10%): resposta consistente, menor proteção contra fim de
  curso;
- curva **progressiva** (~15–30%): endurece no final; adequada a amortecedor de
  mola (*coil*);
- curva **regressiva** (LR aumentando no curso): geralmente indesejável.

**Armadilha do sag:** em quadros fortemente progressivos, 23% de afundamento no
amortecedor podem equivaler a 30% na roda; 30% no amortecedor a 40% na roda.
A UI deve deixar claro se o sag exibido é da roda ou do amortecedor.

### Anti-squat, anti-rise e CoG

- AS/AR são **instantâneos**: mudam com curso, marcha e pose. Reportar no sag e
  ao longo do curso, nunca como um número único.
- CoG afeta fortemente AS/AR. O material cita estimativas da ordem de 1200 mm
  em pedalada e 995 mm em descida moderada; o app deve permitir informar o CoG,
  com esses valores apenas como sugestão.
- AS/AR são calculados no referencial do quadro; o pitch dinâmico típico é de
  poucos graus e o efeito é de segunda ordem — limitação documentada, não
  “corrigir” com precisão falsa (RE).
- Com polia guia (*idler*), a força na polia entra no momento do anti-squat.

## 3. Solver existente e API

`bicicad.kinematics.solver` expõe:

- `Mechanism(design)`: carrega `bodies`, `joints`, `shock` (`maxStroke`,
  opcional `minStroke`); `sweep(step_mm)` retorna linhas com `stroke`,
  `shockLen`, `axle`, `thetaRear`, `state`;
- `instant_centers(mech, rows)`: IC do triângulo traseiro por diferença finita;
- `analyze(design, opts)`: `opts` inclui altura do BB, raio da roda, dentes de
  coroa e pinhão, ângulo da pinça e diâmetro do rotor; retorna `ok`, `rows`
  (curso, trajetória, LR, AS, AR, kickback, chain growth, forças, taxa de roda,
  `pathTravel`, centro de curvatura);
- `dynamic_fork(...)`: referencial no solo; retorna pitch, BB/axles no mundo,
  wheelbase, altura do BB, ângulo de direção efetivo, trail efetivo e curso do
  garfo.

Formato de entrada (presets MIT): lista `bodies` (`id`, `fixed`, `origin`,
`points`, `ref`), lista `joints` (`a`/`b` com corpo e ponto) e `shock` (`a`, `b`,
`maxStroke`). O projeto de cinemática é serializável em JSON.

## 4. Presets

Presets educacionais originais do projeto MIT (coordenadas próprias, não
medições de bicicletas comerciais):

| Preset | Curso aprox. | Arquétipo |
|---|---:|---|
| Pivô único 160 | ~163 mm | Pivô principal único acima do BB; amortecedor direto no triângulo traseiro |
| Paralelogramo 4 barras 140 | ~143 mm | Triângulo traseiro rígido + 2 links (4 barras) |
| Links duplos curtos 170 | ~173 mm | Dois links curtos; trajetória em S; CI avançado à frente do BB |
| Pivô virtual alto + idler 160 | ~159 mm | Pivô virtual alto educacional; polia guia 16T no braço oscilante |
| Rocker-driven 180 | ~183 mm | Amortecedor em balança de 3 furos acionando o triângulo |
| Históricos 1983–2000 (6) | — | Reconstruções de época com roda 26", pivôs estimados e códigos genéricos: pivô único (1983), triângulo unificado (1990), quatro barras (1994), pivô único com link (1996), links duplos (1998), balança triangulada (2000) |

Os históricos são reconstruções documentadas em `research/` do projeto MIT;
não alegar que são medições exatas de modelos comerciais.

## 5. Salvaguardas de edição e varredura

Da revisão de engenharia (RE), a UI/engine de cinemática deve aplicar:

- rejeitar poses que não convirjam ou que se afastem da última pose válida além
  de um limiar proporcional ao passo;
- validar a varredura inteira do candidato: curso monotônico e positivo,
  `LR ≤ 6,5`, sem saltos entre poses, sem perda de linhas, ângulo de
  transmissão dos links entre 20° e 160° no topo/meio/fim do curso;
- sinalizar `LR máximo > 5` como atenção de singularidade;
- IC nulo quando `ω ≈ 0`; não dividir por zero;
- no arraste de pivôs, congelar o enquadramento e calcular o pitch uma única
  vez no início; o eixo traseiro é *scrub* pela trajetória (não move pivô);
- conferir o ACT informado contra o derivado (diferença grande = entradas
  inconsistentes);
- deslocamento extra de gancheira (+0…+30 mm) desloca o eixo traseiro no
  mecanismo;
- bottom-out opcional na rampa final de força.

## 6. Geometria dinâmica (sag) no quadro

O motor estático atual calcula a geometria com suspensão estendida. Para
suspensão total ou garfo com curso, a spec exige:

1. entradas: curso dianteiro/dianteiro efetivo, sag dianteiro/traseiro (mm ou
   % do curso), curso do garfo, A-C, offset, ângulos, raio da roda;
2. θ de pitch por `Δθ = arcsin((Δf − Δr)/WB)` e recálculo de HTA/STA efetivos,
   trail, wheelbase, BB height/drop e stack/reach no referencial do solo;
3. exibir dois estados: **estendido** e **no sag** (não substituir um pelo
   outro);
4. em quadros com suspensão traseira, o `dynamic_fork` do solver fornece o
   estado acoplado (pitch, wheelbase, trail e HTA efetivos, altura do BB)
   usando o deslocamento do eixo traseiro vindo da varredura do linkage;
5. extensão deve reproduzir o estado estático dentro da tolerância do teste.

Exemplo de validação do material (NG/DP): Trail MTB M estático com HTA 65,5°,
offset 44 mm, raio 372 mm → trail 121,2 mm; hardtail com sag dianteiro de
30 mm → HTA 66,92°, trail 110,7 mm.

## 7. Requisitos

| ID | Requisito | Estado |
|---|---|---|
| R-CIN-01 | Solver planar em mm, X frente/Y cima, origem no BB, com Newton + continuação | **feito** (solver) |
| R-CIN-02 | Presets MIT disponíveis no aplicativo, com nome, descrição e curso | **proposto** |
| R-CIN-03 | `pathTravel` separado do curso vertical e usado onde couber | **feito** (solver) / **proposto** (UI) |
| R-CIN-04 | Progressão reportada nas duas convenções (LR e taxa de roda), com rótulo | **parcial** (solver calcula LR; UI não) |
| R-CIN-05 | Anti-squat/anti-rise com CoG informável e indicação de que são instantâneos | **proposto** |
| R-CIN-06 | Pivôs editáveis com salvaguardas de convergência, monotonicidade, LR, transmissão | **parcial** (solver; guardas de UI a fazer) |
| R-CIN-07 | Vista lateral técnica com quadro, traseira, links, amortecedor, rodas, transmissão e cotas | **proposto** |
| R-CIN-08 | Sag/mola: peso do ciclista equipado, sag alvo, mola recomendada, frequência e distribuição de peso | **proposto** |
| R-CIN-09 | Geometria no sag (pitch, HTA/STA efetivos, trail, WB, BB, stack/reach) com estado estendido × sag | **proposto** |
| R-CIN-10 | Exportar projeto de linkage em JSON e curvas/métricas em CSV | **proposto** |
| R-CIN-11 | Presets históricos e modernos com nota de proveniência (educacional/estimado) | **proposto** |
| R-CIN-12 | Testes: equivalência solo×quadro na extensão, paridade Python/JS, monotonicidade e limites | **proposto** (no bicicad) |

## 8. Critérios de aceite

- **Sanidade estática:** com `forkStroke = 0` e sem compressão traseira,
  `dynamic_fork` devolve `pitchDeg = 0`, wheelbase e trail iguais aos do motor
  2D, dentro de 1e-6.
- **Curso:** para cada preset, `pathTravel(final) ≥ |Δy_eixo|` e a diferença é
  explicada por trajetória curva; curso de referência do preset dentro de ±10%
  do valor nominal.
- **Progressão:** as duas convenções são exibidas e não se contradizem; um
  quadro com LR inicial 1,8 e final 2,4 tem progressão LR de −33% (regressiva)
  e progressão de taxa de roda de −43,75%, sinalizadas como regressivas.
- **Salvaguarda:** mover um pivô para uma pose com LR > 6,5 ou transmissão fora
  de 20–160° é rejeitado e a pose anterior é mantida.
- **Paridade:** resultados do solver Python do bicicad conferem com os testes
  do projeto MIT de origem (curso, LR e AS dentro de tolerância documentada).
- **UI:** a vista de cinemática desenha a bike completa em camadas, destaca
  pivôs e links ao passar o mouse, e o painel de sag atualiza as métricas sem
  travar a interface.

## 9. Limitações e não-objetivos

- Estimativas de estudo; não replicam métodos proprietários de ferramentas
  comerciais nem substituem ensaio ou FEA.
- AS/AR no referencial do quadro (pitch de segunda ordem); kickback pelo ramo
  superior; mola linear sem preload.
- Presets históricos são arquétipos com coordenadas próprias.
- A vista lateral com cotas e gráficos é referência visual; o desenho deve ser
  gerado do zero no estilo do bicicad, sem copiar assets.
