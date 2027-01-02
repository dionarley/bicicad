# bicicad

CAD paramétrico 2D para projeto de quadros de bicicleta.

Versão: MVP (Minimum Viable Product)  
Licença: MIT  
Linguagem: Python 3  
Interface: PySide6/Qt  
Saída: SVG 2D (plano lateral)

## O que faz

Recebe parâmetros de geometria do quadro (ângulos, comprimentos, offset do
garfo, raio da roda, etc.) e gera o desenho técnico 2D em SVG, com
visualização interativa na interface gráfica.

Os parâmetros têm faixas baseadas em geometrias publicadas (estrada, pista,
gravel, MTB, BMX/dobráveis) e a geometria é validada: ângulos/medidas fora
da faixa, trail fora de 35–155 mm, tubo superior com inclinação irreal ou
altura de BB fora de 220–340 mm são rejeitados. Na GUI, uma combinação
inválida é revertida ao último valor válido com aviso; o eixo dianteiro é
sempre nivelado com o traseiro. **Stack e reach** são entradas editáveis
(stack 0 = derivado do garfo A-C); o **chainstay** é a distância real
BB → eixo (não a projeção horizontal) e um stack fixo recalcula o A-C
efetivo do garfo para manter os eixos nivelados.

O painel **Cotas do quadro** mostra as medidas de catálogo calculadas
(stack, reach, ETT, ângulo do selim virtual, tubo superior real, wheelbase,
front center, rear center, altura e queda do BB, trail, garfo A-C efetivo e
standover). A **base de especificações** que consolida geometria, categorias,
padrões, materiais, cinemática de suspensão, validação e arquitetura a partir
dos arquivos fornecidos está em [`specs/README.md`](specs/README.md). O painel **Verificações de montagem** aponta folgas de pneu
contra os tubos centralizados e a coroa do garfo, toe overlap, orçamento do
tubo de direção do garfo (caixa + espaçadores + avanço + tampa) e comprimento
necessário do canote (exposição + inserção mínima). O painel **Padrões de
montagem** registra movimento central, eixos dianteiro/traseiro, freio e
caixa de direção.

A janela pode **salvar e abrir projetos** (`.bicicad.json`) com geometria,
medidas de bike fit e padrões de montagem; o arquivo é validado na leitura e
campos desconhecidos são rejeitados.

O desenho técnico 2D traz **cotas gráficas** com setas e linhas de cota
(stack, reach, ETT, wheelbase, front center, chainstay, queda do BB,
standover, offset e ângulos do selim e da direção), **linha do solo** e
hierarquia de traços (quadro em traço principal, rodas mais leves, linha
auxiliar tracejada). No canvas, `+`/`−` ou `Ctrl` + roda ampliam/reduzem,
`0` reenquadra tudo e `D` liga/desliga as cotas; no SVG, `SvgConfig` aceita
`show_dimensions=False` para exportação limpa.

O menu **Arquivo** exporta **SVG técnico** ou **SVG limpo** (só quadro, rodas e
perfis, sem cotas/solo/bike fit/linha auxiliar), **PDF 1:1** (página do tamanho
físico em mm, vetorial) e **DXF 1:1** (R12 em milímetros reais, com camadas
FRAME, FRAME_OUTLINE, WHEELS, DETAILS, BIKE_FIT, DIMENSIONS, AUX_LINE, GROUND
e GHOST). Em **Exibir → Comparar com projeto...** um segundo quadro é
sobreposto tracejado, alinhado pelo BB, com tabela de diferenças das cotas.

A aba **3D** mostra o modelo paramétrico em perspectiva gerado dos mesmos
pontos do 2D: quadro com caixa de direção e movimento central, garfo com coroa
e duas lâminas laterais, traseira com dois pares de escoras, dropouts com
rasgo aberto para o eixo, rodas com pneu/aro/cubo/raios, selim e guidão com
forma, canote, mesa, coroa, pedivela e pedais. O botão **Ciclista** liga e
desliga o manequim 3D gerado do bike fit. Arraste para orbitar, use a roda do
mouse (ou `+`/`−`) para zoom e duplo clique/`R`/`0` para enquadrar.

O desenho 2D também tem **perfis de tubo** com espessura (contorno + miolo,
em duas linhas), **detalhes de fábrica** parametrizados (canote/selim, mesa e
guidão, pedivela/coroa/pedal, coroa do garfo e dropouts) e **camadas
ligáveis/desligáveis** no menu **Exibir → Camadas** (quadro, rodas, detalhes,
bike fit, cotas, linha auxiliar e linha do solo). Ao focar um campo de
geometria no painel esquerdo, o tubo e a cota correspondentes acendem no
desenho em laranja (`#e8590c`).

O seletor **Roda (ISO/ETRTO)** converte o tamanho do pneu em raio externo
(`BSD/2 + largura do pneu`): 700C x 25 → 336 mm, 700C x 40 → 351 mm,
29 x 2.25 → 368 mm, 650B x 47 → 339 mm, 26 x 2.1 → 332,5 mm,
24 x 1.95 → 303 mm, 20 x 1.75 → 247,5 mm, 20 x 2.0 → 253,8 mm.
Fontes: Wikipedia *Bicycle and motorcycle geometry* / *Bicycle frame* e
Sheldon Brown *Tire Sizing* (ISO/ETRTO). O ângulo do tubo do selim é medido
da horizontal, com o topo recuando em direção à roda traseira. O garfo é
desenhado paralelo ao tubo de direção (mesmo ângulo); o offset do garfo fica
como um segmento perpendicular no fim da lâmina, junto ao eixo dianteiro.
Uma linha imaginária vermelha tracejada, paralela ao garfo/direção, cruza o
centro do eixo dianteiro (do solo até a altura da coroa), no canvas e no SVG.

O combo **Categoria / modelo** aplica geometrias completas e validadas de
estrada corrida/endurance, gravel, MTB XC/trail/enduro, pista, BMX, urbana e
dobrável; alterar um valor manualmente volta para "Personalizado".

O painel **Bike fit** calcula altura e recuo do selim (LeMond 0,883 × entreperna
ou regra dos 109%), altura do guidão, drop e alcance a partir das medidas do
ciclista (entreperna com calçado ou + solado, altura total, largura dos
ombros, pedivela/estilo, mesa, ângulo da mesa, espaçadores, avanço e
inclinação do selim). Seguindo referências clássicas de bike fit (artigo de
Adriano Leonardi / escola “Onde Pedalar”), também sugere:
- tipo de tronco pela razão altura/entreperna (`< 2,0` curto, `2,0–2,2`
  proporcional, `> 2,2` longo);
- comprimento de pedivela pela entreperna e estilo (força +5 mm, cadência
  −5 mm);
- largura de guidão a partir da largura dos ombros;
- recuo do selim por KOPS estimado (joelho em relação ao eixo do pedal com o
  pedivela na horizontal), flexão do joelho no BDC e ângulo ombro–tronco/braço
  (~90°);
- inclinação recomendada do selim (−2° a −1°) e alinhamento do eixo do pedal à
  bola do pé (aviso se avançado).

O combo **Preset de ciclista** preenche altura, entreperna, largura dos ombros
e comprimento do pé (estrada 178/84, estrada 166/77, MTB 180/85, urbano
170/79 e passeio 160/74) sem alterar pedivela, mesa, espaçadores ou método;
qualquer edição manual volta para "Personalizado".

O manequim 2D é uma **silhueta 1:1** preenchida (tronco/pelve, pescoço,
cabeça, braços, mãos, coxas, pernas e pés) gerada por `bicicad.rider` a partir
do `FitResult`: quadril, joelho, tornozelo, ombro e guidão são exatamente os
pontos do fit; cotovelo, cabeça e pé são derivados das medidas do ciclista.
Ela aparece atrás do quadro no canvas, no SVG/PDF (preenchida, antes dos tubos)
e como polilinhas fechadas no DXF, junto com os marcadores azuis de selim e
guidão. As sugestões são heurísticas de orientação e podem ser sobrescritas
manualmente.

A interface tem identidade visual própria: tema claro de papel técnico
(fundo creme, cartões marfim, texto ardósia e acento verde-petróleo), títulos
em serifa (Caladea), corpo em Carlito e valores em monoespaçada. Contraste
WCAG 2.2 AA/AAA e foco visível nos controles. Tokens e folha de estilo ficam
em `src/bicicad/gui/theme.py`.

Inclui o solver de cinemática de suspensão do projeto
[bike-kinematics](https://github.com/dionarley/bike-kinematics) (MIT) em
`src/bicicad/kinematics/solver.py`.

## Instalação e uso (local, com uv)

```bash
# Instala dependências e cria .venv
uv sync

# Executa a interface gráfica
uv run bicicad-gui

# Gera o SVG de exemplo em output/frame_side.svg
uv run bicicad

# Roda os testes
uv run pytest tests/ -v
```

Alternativa sem ativar `.venv`:

```bash
PYTHONPATH=src uv run --with pytest pytest tests/ -v
```

No NixOS, `nix-shell` fornece Python + PySide6 + libs gráficas para rodar a
GUI localmente:

```bash
nix-shell --run "python -m bicicad.gui_app"
```

## Flatpak (instalação local)

O app-id é `com.dionarley.bicicad` e usa o runtime
`org.freedesktop.Platform/x86_64/26.08` (que já inclui Python 3.14 e as
bibliotecas X11/XCB/GL).

```bash
# Empacota (PySide6-Essentials abi3 + código) e instala no Flatpak do usuário
./flatpak-build/build-local.sh

# Executa
flatpak run com.dionarley.bicicad

# Smoke test offscreen (sem display)
flatpak run --env=QT_QPA_PLATFORM=offscreen com.dionarley.bicicad --smoke-test
```

O script `flatpak-build/build-local.sh` empacota sem precisar do SDK do
Flatpak (útil quando o SDK não está instalado / falta espaço em disco), usando
`flatpak build-export` e um repositório OSTree local. O manifest
`flatpak-build/com.dionarley.bicicad.json` é a alternativa padrão via
`flatpak-builder` (requer `org.freedesktop.Sdk//26.08`).

## Estrutura

```
bicicad/
├── LICENSE
├── README.md
├── pyproject.toml
├── flatpak-build/
│   ├── build-local.sh              # empacota e instala sem SDK
│   └── com.dionarley.bicicad.json  # manifest flatpak-builder (requer SDK)
├── specs/
│   └── geometria.md
├── src/bicicad/
│   ├── __init__.py
│   ├── geometry.py                 # cálculo de nós e tubos do quadro
│   ├── svg_export.py               # geração de arquivos SVG
│   ├── main.py                     # ponto de entrada CLI (exemplo)
│   ├── bikefit.py                  # bike fit clássico + presets de ciclista
│   ├── rider.py                    # silhueta 1:1 do ciclista a partir do fit
│   ├── checks.py                   # folgas de pneu, toe overlap, orçamentos
│   ├── standards.py                # padrões de montagem (BB, eixos, freio, caixa)
│   ├── project.py                  # salvar/abrir projeto .bicicad.json
│   ├── model3d.py                  # malha 3D paramétrica (quadro, garfo, rodas, ciclista)
│   ├── dimensions.py               # cotas gráficas (lineares + ângulos + solo)
│   ├── details.py                  # detalhes de fábrica (selim, guidão, pedivela)
│   ├── layers.py                   # camadas, perfis e destaque de parâmetro
│   ├── comparison.py               # diferenças entre dois quadros
│   ├── dxf_export.py               # DXF 1:1 (R12, mm)
│   ├── pdf_export.py               # PDF 1:1 vetorial
│   ├── gui_app.py                  # launcher da GUI (+ --smoke-test)
│   ├── gui/
│   │   ├── main_window.py          # janela principal, arquivo e exportação
│   │   ├── parameters.py           # painel de parâmetros (spinboxes)
│   │   ├── bikefit_panel.py        # painel de bike fit
│   │   ├── standards_panel.py      # padrões de montagem
│   │   ├── metrics_panel.py        # cotas calculadas
│   │   ├── checks_panel.py         # verificações de montagem
│   │   ├── view3d.py               # visualizador 3D em perspectiva (QPainter)
│   │   ├── theme.py                # identidade visual, tokens e QSS
│   │   └── canvas.py               # canvas QGraphicsView do quadro
│   └── kinematics/
│       └── solver.py               # solver de cinemática (bike-kinematics, MIT)
└── tests/
    ├── test_geometry.py
    ├── test_svg_export.py
    └── test_flatpak.py
```

## Próximos passos (pós-MVP)

- Import/export DXF e PDF 1:1
- Perfis de tubo, BOM e ângulos de miter
- Overlay de bike fit e comparação entre quadros
- Visualização 3D
