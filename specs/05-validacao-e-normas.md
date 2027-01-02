# 05 — Validação, folgas e conformidade

Este pilar define o que **bloqueia**, o que **avisa** e o que é apenas
**informativo**. Fontes: `Núcleo Geométrico 2D e Equações Trigonométricas.md`
(**NG**), `Dados Para App De Quadros.pdf` (**DP**) e
`The-Paterek-Manual.pdf` (**PM**, apenas para contexto clássico).

## 1. Níveis de validação

| Nível | Efeito | Exemplos |
|---|---|---|
| **Erro** | Rejeita a entrada/preset; a geometria anterior é mantida | Valor fora da faixa; padrão desconhecido; geometria impossível; eixo dessincronizado |
| **Aviso** | Mantém a geometria; exibe valor, limite e fonte | Folga de pneu baixa; toe overlap; orçamento de tubo de direção/canote; recomendação clássica fora da faixa |
| **Informativo** | Não altera nada; mostra referência | Classificação ISO de toe overlap; checklist UCI; norma aplicável ao tipo de quadro |
| **Bloqueio opcional** | Só quando o usuário ativa um modo (ex.: “UCI Legal”) | Limites de competição |

Erros são `ValueError` na camada de modelo; avisos e informações são objetos de
resultado com `code`, `severity`, `value`, `limit`, `message` e `source`.

## 2. Faixas e invariantes já implementadas

Fonte única: `PARAM_FIELDS` em `src/bicicad/geometry.py` (detalhadas em
[`geometria.md`](geometria.md)).

- Ângulo do tubo do selim 66–79°; ângulo da direção 62–75°.
- Tubo do selim 400–620 mm; tubo de direção 90–220 mm.
- Chainstay 320–480 mm; reach 320–520 mm; stack 0–800 mm (0 = derivado do A-C).
- Garfo A-C 320–560 mm; offset 30–80 mm; BB drop −40–85 mm; raio de roda
  240–385 mm.
- **Trail** entre 35 e 155 mm:
  `trail = (R·cos(αh) − f) / sin(αh)`.
- **Ângulo do tubo superior** entre −5° e 25°.
- **Altura do BB** `R − bb_drop` entre 220 e 340 mm (em 20" o BB pode ficar
  acima da linha dos eixos, `bb_drop < 0`).
- **Eixos nivelados** e garfo paralelo à direção com offset perpendicular.

Leitura da faixa de trail: o material clássico (PM) fala em conforto de
**50–70 mm** para estrada 700C/27"; a faixa global 35–155 mm cobre BMX (baixo),
estrada e MTB moderna (alto). O bicicad deve exibir a faixa clássica como
orientação por categoria, sem invalidar MTB/BMX.

## 3. Folgas e verificações de montagem

### 3.1 Implementadas (`bicicad.checks`)

| Verificação | Regra | Severidade |
|---|---|---|
| Folga lateral do pneu | Distância mínima entre o círculo do pneu e os tubos centralizados, menos raio do pneu; mínimo **6 mm** | Aviso/erro conforme o caso |
| Folga pneu–coroa do garfo | `fork_crown.y − (front_axle.y + R)`; mínimo **6 mm** | Aviso |
| Toe overlap | Ponta do pé no pedivela a 3h além da borda traseira do pneu dianteiro; aviso acima de **25 mm** | Aviso |
| Orçamento do tubo de direção | `HT + headset_stack + spacer_stack + stem_clamp + 5`; compara com o comprimento do steerer | Aviso (curto, margem < 5 mm, sobra > 100 mm) |
| Canote | Comprimento total = exposição + inserção mínima; avisa se > 400 mm ou se inserção mínima > `seat_tube_length − 40` | Aviso |

Limitação 2D declarada: escoras, vigas traseiras e lâminas do garfo ficam fora
do plano do pneu; a folga lateral delas não é calculada.

### 3.2 Toe overlap — referência ISO e Fórmula de Front Center

Tabela de folga mínima recomendada (NG/DP, atribuída ao BikeCAD/ISO):

| Tipo de bicicleta | Sem retenção do pé (mm) | Com retenção (mm) |
|---|---:|---:|
| Cidade / trekking | 100 | 89 |
| Juvenil (young adult) | 89 | 89 |
| Montanha (MTB) | 100 | 89 |
| Corrida / estrada | 100 | 89 |

Estimativa analítica preliminar de Front Center mínimo (Cycling UK, citada em
NG/DP):

```text
FC_min = sqrt((R_d/2 + T_s + M_c + C_ISO)² − d_lat²) + L_crank
```

onde `R_d/2` é o raio do aro, `T_s` a altura radial do pneu, `M_c` a folga para
para-lama, `C_ISO` a folga ISO, `d_lat` o deslocamento lateral combinado e
`L_crank` o comprimento do pedivela. Exemplos do material: 700 × 37C com
para-lama (M_c = 20 mm), pedivela 172,5 mm, `d_lat` = 130 mm, `C_ISO` = 100 mm →
~622,1 mm; 700 × 28C sem para-lama, pedivela 165 mm → ~584,3 mm.

Convém exibir **as duas leituras**: a folga/sobreposição geométrica em mm e a
classificação ISO (atinge/não atinge 100/89 mm). Reduzir o pedivela (ex.: 175 →
165 mm, ou 145 mm em quadros pequenos) é a intervenção mais direta para ganhar
folga sem mudar o quadro.

### 3.3 Regras de padrões e compatibilidade (a implementar)

- UDH: M12 × 1.0, 12,7 mm de rosca, assimetria ~3,5 mm, CS mínimo 425 mm e
  crescimento máximo 27 mm (ver [`02-padroes-e-interfaces.md`](02-padroes-e-interfaces.md)).
- Freios: Flat 34 (quadro) / 70 (garfo); Thru Bolt 34 (garfo); Post 74 com
  engajamento de rosca 9–13 mm; IS 51.
- Caixa de direção: ângulo de rolamento (36° × 45° vs 45° × 45°) não permutável.
- Roteamento interno: raio mínimo 50 mm, ângulo acumulado máximo 500°,
  terminal 5,7 (+0,1) mm.
- Padrões de eixo × OLD × dropout (Boost 110/148, Super Boost 157, fat
  150/197 etc.).
- Furação de garrafa e acessórios: ver biblioteca de braze-ons no pilar 03.

## 4. Normas e conformidade

As normas abaixo são **referências para checklist e avisos**, não uma
certificação. Antes de transformar qualquer número em regra bloqueante,
confirmar no texto oficial vigente.

### 4.1 Internacionais

- **ISO 4210** (série; edição 2023 como referência do material: Partes 1–9,
  Parte 10 para EPACs): requisitos mínimos de segurança e métodos de ensaio de
  fadiga e impacto para quadros e garfos.
- **EN 15194:2017+A1:2023**: bicicletas assistidas eletricamente (EPAC) com
  potência nominal contínua máxima **250 W** e corte progressivo da assistência
  a **25 km/h**; acopla requisitos elétricos, compatibilidade eletromagnética
  (EN 55014-1/-2) e segurança de baterias (EN 50604-1) a testes mecânicos
  derivados da ISO 4210.
- **Bicicletas de carga:** DIN 79010 (Alemanha) e EN 17860 (Europa); o material
  cita elevação do peso bruto máximo avaliado de **120 kg** (ISO 4210/EN 15194)
  para **250 kg** (uma via/duas rodas), **300 kg** (multivia/três ou mais
  rodas) e até **650 kg** em cargueiras pesadas.
- **Alerta de rigor:** o material menciona uma suposta revisão “ISO 4210:2025”
  com números de ensaio ampliados (ex.: 200.000 ciclos a 1.500 N para e-bikes,
  50.000 ciclos a 500 N para suportes de freio a disco e pré-condicionamento
  UV/úmido/térmico). Isso **não foi confirmado** em documento oficial ISO e
  **não deve** entrar como requisito normativo. Se usado como parâmetro interno
  conservador de engenharia, fica marcado como “não verificado”.

### 4.2 Brasil

- **Portaria Inmetro nº 202/2021:** certificação compulsória de componentes de
  bicicleta de uso adulto (inclui quadro rígido e garfo rígido); validade de 4
  anos mediante manutenções; base técnica na série ABNT NBR.
- **ABNT NBR 14714:2013** — *Veículo de duas rodas — Bicicleta — Quadro e garfo
  rígido — Requisitos de segurança*: aplicável a quadros com distância entre o
  centro do eixo traseiro e o centro do movimento central **superior a
  320 mm**. Parâmetros de ensaio documentados: queda de massa de **22,5 kg** de
  **180 mm** sobre o rolete/garfo; impacto do conjunto quadro/garfo com massa
  distribuída de **70 kg**; fadiga cíclica do garfo com **±450 N** durante
  **100.000 ciclos** a **6–10 Hz**.
- Complementares citadas: NBR 14713:2014 (guidão e suporte), NBR 15966:2014
  (garfo de suspensão), NBR 14868:2015 (conjunto de travões).

### 4.3 UCI (competição de estrada e pista)

Modo opcional “UCI Legal” — limites extraídos do Guia de Clarificação Técnica
citado no material (versões 2021/2023/2025):

| Artigo | Parâmetro | Limite |
|---|---|---|
| 1.3.012 | Dimensões globais máximas | Comprimento ≤ 185 cm; largura ≤ 50 cm (tandem ≤ 270 cm); guidão ≥ 350 mm |
| 1.3.013 | Recuo mínimo da ponta do selim | ≥ 50 mm atrás do plano vertical do BB (salvo isenção morfológica; regras TT por categoria de altura até 2026+) |
| 1.3.014 | Inclinação e comprimento do selim | Inclinação máxima 9°; comprimento 240–300 mm |
| 1.3.015 | Altura do eixo do BB ao solo | 240–300 mm |
| 1.3.016 | Distância horizontal BB → eixo dianteiro | 540–650 mm |
| 1.3.017 | Abertura interna máxima | Garfo dianteiro ≤ 115 mm; triângulo traseiro ≤ 145 mm |
| 1.3.018 | Diâmetro total das rodas com pneu | 550–700 mm; cyclocross pneu ≤ 33 mm |
| 1.3.019 | Peso mínimo da bicicleta completa | 6,800 kg sem acessórios removíveis |
| Regras de quadro | Caixas/triângulos de compensação | Triângulos isósceles de 8 cm permitidos nas junções (exceto entre chainstay e seatstay); caixa inferior do tubo do selim ≤ 60 mm abaixo do BB |

Os regulamentos UCI mudam com frequência; o modo UCI deve mostrar a data da
tabela usada e avisar que a conferência oficial é do organizador.

## 5. Requisitos

| ID | Requisito | Estado |
|---|---|---|
| R-VAL-01 | Resultado de verificação estruturado (`code`, `severity`, `value`, `limit`, `message`, `source`) | **proposto** |
| R-VAL-02 | Erros bloqueiam e preservam o último estado válido; avisos não bloqueiam | **parcial** (GUI mantém último valor válido) |
| R-VAL-03 | Toe overlap exibido em mm e classificado contra a tabela ISO (100/89 mm) sem virar erro global | **proposto** |
| R-VAL-04 | Front Center mínimo calculado pela fórmula publicada e comparado ao FC real | **proposto** |
| R-VAL-05 | Verificação de UDH, freios, roteamento e eixos cruzando padrões × geometria | **proposto** |
| R-VAL-06 | Checklists ISO 4210 / EN 15194 / ABNT NBR 14714 informativos, com norma e ressalva | **proposto** |
| R-VAL-07 | Modo UCI opcional, com data da tabela e limites separados das faixas gerais | **proposto** |
| R-VAL-08 | Nunca apresentar verificação como certificação; texto e UI deixam claro o escopo | **feito** (política) / **proposto** (UI) |

## 6. Critérios de aceite

- Teste de estrutura: toda verificação retorna os seis campos; `severity` é
  `erro`, `aviso` ou `info`.
- Teste de preservação: valor fora da faixa gera `ValueError` e não altera o
  projeto; aviso de folga não impede salvar/exportar.
- Teste ISO: quadro pequeno com sobreposição de 30 mm gera aviso de overlap e
  classificação “não atende 89/100 mm”, sem bloquear; quadro que atende 100 mm
  não gera aviso.
- Teste Front Center: exemplos do material (700 × 37C com para-lama → ~622 mm;
  700 × 28C sem para-lama, pedivela 165 → ~584 mm) reproduzem a fórmula dentro
  de 1 mm.
- Teste UCI: bicicleta com BB height 270 mm, FC 600 mm e selim recuado 60 mm
  passa; BB height 310 mm ou FC 660 mm acusa violação quando o modo está ativo.
- Teste de fonte: nenhum valor marcado “não verificado” (ex.: “ISO 4210:2025”)
  aparece como regra bloqueante.
