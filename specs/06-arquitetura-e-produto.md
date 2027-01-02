# 06 — Arquitetura, produto e plano incremental

Último pilar da base: como os dados e regras dos pilares 01–05 viram software
sem comprometer o motor atual. Fontes: `Núcleo Geométrico 2D e Equações
Trigonométricas.md` (**NG**), `Dados Para App De Quadros.pdf` (**DP**) §Arquitetura
e `bike-kinematics/` (**BK**), mais o fluxo do configurador de referência
fornecido (usado só como estudo de UX).

## 1. Arquitetura em cinco camadas

| Camada | Responsabilidade | Módulos atuais / propostos |
|---|---|---|
| **1. Motor geométrico** | Equações 2D estáticas, sag, cinemática de suspensão | `geometry.py`, `bikefit.py`, `rider.py`, `dimensions.py`, `kinematics/`; sag a integrar |
| **2. Base de componentes** | Tabelas normalizadas: rodas/ETRTO, BB, S.H.I.S., eixos, freios, UDH, tubos, braze-ons, presets | `geometry.py` (`WHEEL_PRESETS`, `FRAME_PRESETS`), `standards.py`; propostos `wheels.py`, `tubes.py`, `components.py` |
| **3. Motor de regras e validação** | Faixas, folgas, rosca, raios de cabo, limites ISO/ABNT/UCI, severidade e fonte | `checks.py`; proposto `validation.py` com códigos e severidade |
| **4. Renderizador vetorial/3D** | Canvas 2D, SVG/PDF/DXF, malha 3D, camadas, destaque, vista de cinemática | `svg_export.py`, `dxf_export.py`, `pdf_export.py`, `model3d.py`, `gui/canvas.py`, `gui/view3d.py`; propostos `miter_export.py`, `kinematics_view.py` |
| **5. Exportação e relatórios** | Projeto JSON/XML, CSV/HTML, PDF de setup, moldes de corte, STEP/FreeCAD | `project.py`, exportadores atuais; propostos relatório e lote |

Regra de dependência: camadas de baixo nível (1 e 2) não importam GUI nem
exportadores; a GUI consome modelos e validações. O motor não deve depender de
PySide6 para rodar em testes de host.

## 2. Modelo de projeto

Estado atual: `Project(params, fit, standards)` em JSON `version = 1`, com
rejeição de campos desconhecidos e de versão diferente.

Proposta de evolução (compatível com v1):

```text
Project v2
  version: 2
  meta: { name, category, size_label, created, modified, app_version }
  params: FrameParams
  fit: FitInput + FitResult resumido (recalculável)
  standards: FrameStandards (escolhas)
  wheels: { front: {bsd_mm, tire_width_mm, pressure?}, rear: ... }  # mullet possível
  tubes: [ { position, tube_profile_id, length_mm, butt_profile?, cut_angle? } ]
  components: [ { type, standard_key, position?, source? } ]       # freios, braze-ons
  suspension: { linkage_design, shock, fork_travel_mm, sag_rear_pct, sag_front_pct, rider_weight_kg, cog_height_mm, options }
  validation: { mode: "livre" | "uci" | "iso", overrides? }
  exports: { last_dir? }                                           # não normativo
```

Regras:

1. Carregar v1 deve funcionar sem perda; salvar v2 com `version = 2`. Versão
   desconhecida é rejeitada com mensagem clara.
2. Campos derivados não são persistidos como verdade: ângulos efetivos, trail,
   wheelbase e cotas são recalculados na carga (podem ser guardados como
   cache, nunca como entrada).
3. `tubes` e `suspension` são opcionais: um projeto sem eles continua válido.
4. Toda escolha de padrão pertence ao projeto; bibliotecas de catálogo podem
   evoluir sem invalidar projetos antigos enquanto a chave existir.
5. Migração é testada com projeto v1 real (fixture) e com projeto v2 ida e
   volta (`save` → `load` → `save` idêntico em conteúdo canônico).

## 3. Exportação

| Saída | Uso | Estado |
|---|---|---|
| SVG técnico / limpo | Edição vetorial, troca com laboratório | **feito** |
| PDF 1:1 do desenho | Impressão em escala, prancha técnica | **feito** |
| DXF 1:1 (R12, mm, camadas) | CAM/CNC, intercâmbio | **feito** |
| Projeto JSON | Persistência, automação, testes | **feito (v1)**; v2 proposto |
| Relatório CSV/HTML | Cotas finais e verificações para cliente/fornecedor | **proposto** |
| PDF de setup (geometria + cinemática + mola) | Documento de configuração no estilo de um “setup sheet” | **proposto** |
| PDF em lote / comparação sobreposta multi-modelo | Comparar variantes treinadas | **proposto** |
| Moldes de miter em PDF/SVG 1:1 | Corte e acabamento manual/CNC | **proposto** |
| Lista de corte + BOM | Compra de tubos, orçamento | **proposto** |
| STEP ou macro FreeCAD | Sólido 3D para CAD externo | **proposto** (opcional; não bloquear o MVP) |

Nota técnica do material: DXF direto fica difícil com componentes complexos;
manter o SVG de alta fidelidade como fonte e converter quando necessário. No
bicicad o DXF atual é geométrico e próprio; DXF de peças complexas pode vir de
SVG convertido.

## 4. UX e fluxo de produto

O configurador de referência inspirou o seguinte fluxo (nomes e telas são do
bicicad; nada de marca, cor ou asset de terceiros):

1. **Começar:** “Projeto novo”, “Abrir projeto”, “Comparar com projeto” e
   “Começar por categoria”. A pergunta “de onde você parte?” (bike nova, bike
   atual, outra marca) só é útil quando houver comparação e recomendação; pode
   entrar depois, sem bloquear o editor.
2. **Projeto / Geometria (2D):** painel esquerdo com parâmetros, categoria,
   bike fit, padrões; direita com desenho técnico, cotas e verificações. Já
   implementado.
3. **Suspensão (MTB):** vista lateral da bike completa com quadro, traseira,
   links, amortecedor, rodas e transmissão; pivôs editáveis; tabela de pontos;
   gráficos de leverage, anti-squat, anti-rise, kickback e trajetória do eixo;
   controle de sag (traseiro/dianteiro) e mola; estado estendido × sag.
   Inspirado na captura fornecida; a desenhar do zero.
4. **Bike fit:** já existe (painel, presets, manequim 2D/3D).
5. **Verificações:** lista única com severidade, valor, limite e fonte;
   expansível por norma (ISO/ABNT/UCI).
6. **Comparar / Laboratório:** comparar dois quadros/projetos (o
   `comparison.py` já compara cotas); evoluir para comparar setups de suspensão
   e exportar PDF.
7. **Exportar:** SVG, PDF, DXF, relatório, moldes, projeto.

Princípios de UX (skill `ui-ux-design`, WCAG 2.2 AA, identidade própria):

- **Sem sobrecarga:** campos avançados (padrões, suspensão, tubos) em seções
  progressivas; o caminho básico é geometria → desenho → verificações.
- **Vocabulário consistente:** “ângulo do tubo do selim” (não “seat angle”
  solto), “stack”, “reach”, “trail”, “sag da roda” × “sag do amortecedor”.
- **Unidades visíveis:** mm e graus; BMX pode mostrar polegadas entre
  parênteses, cálculo interno em mm.
- **Feedback imediato:** alteração inválida reverte ao último valor válido com
  mensagem; verificações atualizam sem diálogo modal.
- **Acessibilidade:** foco visível, contraste AA, alvos ≥ 24 × 24 px, atalhos
  documentados (hoje: `+`/`−`/`0`/`D`/`R`).
- **Offline e portátil:** Flatpak, sem Qt3D/QtQuick3D, sem rede obrigatória;
  arquivos do usuário em disco.
- **Sem marca alheia:** README, specs, tema e janela principal não citam marca
  de terceiros; testes protegem isso.

## 5. Épicos incrementais e critérios de aceite

Ordem sugerida; cada épico é independente e testável.

### E1 — Dados de rodas e categorias (pilar 01)

- Expandir `WHEEL_PRESETS` para cobrir a tabela ETRTO (incluindo 349, 451, 24",
  fat, 29+), mantendo os presets atuais.
- Adicionar campos de categoria/tamanho e presets de BMX Race, Dirt Jump,
  touring, fat, dobrável, holandesa, cargo e infantil.
- Exibir unidade dupla em BMX.
- **Aceite:** testes de todos os presets; nenhum preset atual quebra; UI mostra
  categoria e roda com BSD.

### E2 — Catálogo de padrões e validação de interfaces (pilar 02)

- Estruturar opções com cotas (tabelas de BB, S.H.I.S., eixos, freios, UDH).
- Regras de incompatibilidade e seleção de UDH.
- Desenho 2D/3D da caixa do BB e tubo de direção conforme padrão escolhido.
- **Aceite:** testes de compatibilidade; UDH testado; projeto JSON guarda
  escolhas; desenho muda quando o padrão muda.

### E3 — Biblioteca de tubos, massa e BOM (pilar 03)

- Módulo `tubes.py` com catálogo 4130, perfis butted e materiais; massa e seção
  calculadas.
- Seleção de tubos por posição do quadro; massa estimada e BOM; preço opcional
  datado.
- Avisos clássicos por categoria (trail 50–70 mm em estrada clássica etc.).
- **Aceite:** testes de catálogo e massa (ver 03 §6); BOM exportável em CSV;
  nenhum preço influencia cálculo.

### E4 — Validação estruturada e normas (pilar 05)

- `validation.py`: código, severidade, valor, limite, fonte.
- Toe overlap ISO, Front Center mínimo, UDH/cabos/freios, checklists
  ISO/EN/ABNT e modo UCI opcional.
- **Aceite:** testes da §6 de 05; UI lista verificações com severidade e fonte.

### E5 — Cinemática de suspensão no produto (pilar 04)

- Embutir presets MIT (modernos e históricos) em dados do bicicad; testes de
  paridade com o projeto de origem (MIT, crédito preservado).
- Vista lateral de cinemática com cotas, gráficos e edição de pivôs com
  salvaguardas.
- Sag, mola, frequência, distribuição de peso e geometria no sag.
- Exportação CSV/JSON e inclusão no projeto.
- **Aceite:** critérios da §8 de 04; sem dependência de Qt3D; GUI em Flatpak
  testada offscreen.

### E6 — Fabricação e exportação avançada (pilares 03 e 06)

- Moldes de miter 1:1, lista de corte, gabaritos de alinhamento.
- Relatório CSV/HTML e PDF de setup; exportação em lote; STEP/FreeCAD opcional.
- **Aceite:** PDF 1:1 com MediaBox físico; curva de miter conferida
  analiticamente; relatório contém cotas, verificações e fontes.

## 6. Riscos e decisões abertas

| Tema | Risco | Decisão sugerida |
|---|---|---|
| Dados secundários | Valores compilados podem ter erro ou estar datados | Confirmar em fonte primária antes de regra bloqueante; manter tabela de referência com fonte/data |
| Faixas × categorias | Faixa global aceita geometria estranha para a categoria | Avisos por categoria sem bloquear fora de norma |
| Normas | ISO/ABNT/UCI mudam | Checklists com versão/data; jamais prometer certificação |
| Escopo de cinemática | Solver é estimativa planar | Rotular como estudo; não vender como FEA nem como ferramenta proprietária |
| Projeto v2 | Migração quebrar projetos salvos | Fixtures v1 + teste de ida e volta; campos novos opcionais |
| Preço de tubos | Mudança de preço invalida orçamento | Preço opcional, datado, nunca normativo |
| Marca de terceiros | Vazamento de identidade de referência | Teste de marca ampliado para todas as specs; nenhum asset copiado |
| Flatpak | Novas libs (ex.: Qt3D) pesam | Manter QPainter; nenhuma dependência gráfica nova sem decisão explícita |

## 7. Definição de pronto para qualquer épico

1. Spec do pilar atualizada com requisito e fonte.
2. Testes de host cobrindo dados, regras e casos de borda; GUI testada no
   Flatpak quando aplicável.
3. `./flatpak-build/build-local.sh` com `GUI_VALIDATION_OK`/`SMOKE_OK` quando o
   produto mudar.
4. Screenshots 2D/3D/vista nova revisados quando houver mudança visual.
5. Sem marca de terceiros em README/specs/tema/janela principal.
6. Commit em português no padrão do repositório e push para `main` (ou branch
   acordada).
