# Base de especificações do bicicad

Esta pasta reúne a base de specs do **bicicad** (CAD paramétrico 2D/3D de
quadros de bicicleta, MIT, PySide6, Flatpak) construída a partir dos arquivos
fornecidos pelo usuário na pasta `bike app developer/`.

O objetivo é transformar aquele material — relatórios, planilha de tubos,
manual de framebuilding, solver de cinemática, configurador de referência e
telas — em requisitos verificáveis, dados de referência e critérios de aceite,
sem inventar números e sem copiar marca, código ou identidade visual de
terceiros.

## Como ler

- Unidades: **mm**, **graus**, **N**, **MPa** e **kg** salvo indicação contrária.
- Coordenadas do projeto 2D: origem no centro do movimento central (BB), X para
  a frente, Y para cima — ver [`geometria.md`](geometria.md).
- Estado de cada requisito:

| Estado | Significado |
|---|---|
| **feito** | Implementado e coberto por testes no repositório |
| **parcial** | Existe base no código, mas falta escopo, validação ou integração |
| **proposto** | Requisito especificado, ainda sem implementação |
| **referência** | Dado de consulta; não é uma promessa de funcionalidade |

- Toda tabela de dados deve indicar a fonte. Quando o material de origem é uma
  compilação secundária (com citações), o dado é tratado como **referência a
  confirmar** antes de virar regra bloqueante.
- Valores proprietários ou não confirmados não são extrapolados.

## Mapa das fontes

Pasta de origem: `bike app developer/` (fornecida pelo usuário).

| Fonte | O que traz de pilar | Uso no bicicad |
|---|---|---|
| `Núcleo Geométrico 2D e Equações Trigonométricas.md` | Equações estáticas e de sag, ETRTO, referências por categoria, interfaces, materiais, normas, arquitetura | Base principal de dados e requisitos |
| `Dados Para App De Quadros.pdf` | Mesmo relatório em PDF (18 p.), com lista de trabalhos citados | Conferência e rastreabilidade das citações |
| `Research Report BMX.md` | Recorte de BMX Freestyle/Race, ETRTO, Dirt Jump, Pista, estrada/gravel por tamanho, dobráveis, cargo | Dados de categorias; contém ruído de geração (trechos de raciocínio e citações `[cite: ...]`) que **não** deve ser copiado para o produto |
| `The-Paterek-Manual.pdf` | Manual clássico de framebuilding (434 p., 2005/2006): geometria de quadro, folgas, luvas, brazagem, alinhamento, gabaritos | Pilar de fabricação e vocabulário de oficina; é referência histórica, não norma atual |
| `Tubos_4130_Medidas_e_Conversoes-v3.xlsx.ods` e PDF correspondente | Catálogo de tubos 4130: 53 referências, 20 diâmetros externos de 7,94 a 69,85 mm, paredes de 0,71 a 4,78 mm, preços em BRL | Biblioteca de tubos, conversões pol→mm e BOM (preço é foto datada, não regra) |
| `CROMO-MOLIBDÊNIO - Fibraer*.html` | Páginas de loja que corroboram o catálogo de tubos 4130 | Conferência de nomes/dimensões |
| `bike-kinematics/` (MIT) | Solver planar de suspensão, 11 presets, revisão de engenharia, referências | Módulo de cinemática; o código MIT já está em `src/bicicad/kinematics/` |
| Configurador web de referência (pasta fornecida) | Fluxo de setup, wizard, laboratório de comparação, comparação com outra bike, vistas laterais, tabelas e exportação PDF | **Somente** referência de fluxo e funcionalidades; nenhum código, marca ou paleta é incorporado |
| `download (1).png` e capturas de ferramentas de linkage | Linguagem visual de vista lateral técnica com cotas, links, amortecedor e gráficos | Referência visual para a vista de cinemática do bicicad (desenhada do zero) |

### Regras de licença e identidade

1. O bicicad é **MIT** e não deriva de código de terceiros com licença
   restritiva. O solver de cinemática vem de projeto MIT próprio, com crédito.
2. Nenhuma marca de terceiros aparece em README, specs, tema ou janela
   principal. Nomes de produtos e padrões citados como referência técnica
   (ex.: padrões de movimento central, modelos usados para calibrar faixas)
   ficam restritos a tabelas de dados e fontes.
3. A identidade visual é a do bicicad (paleta papel/verde-petróleo, Caladea,
   Carlito, DejaVu Sans Mono). O configurador de referência serve apenas para
   estudar fluxos e recursos.
4. Nenhum texto com trechos de raciocínio automático (o relatório de BMX tem)
   entra em spec ou interface.

## Pilares e documentos

| Pilar | Documento | Conteúdo |
|---|---|---|
| 1. Núcleo geométrico | [`geometria.md`](geometria.md) (implementado) + [`01-categorias-e-rodas.md`](01-categorias-e-rodas.md) | Equações 2D, sag, trail, ETRTO, categorias, presets e tamanhos |
| 2. Padrões e interfaces | [`02-padroes-e-interfaces.md`](02-padroes-e-interfaces.md) | Movimento central, caixa de direção S.H.I.S., eixos, freios, UDH, roteamento |
| 3. Materiais, tubos e fabricação | [`03-materiais-tubos-e-fabricacao.md`](03-materiais-tubos-e-fabricacao.md) | Propriedades, catálogo 4130, perfis butted, regras e operações de oficina |
| 4. Cinemática de suspensão | [`04-cinematica-suspensao.md`](04-cinematica-suspensao.md) | Solver planar, referências quadro×solo, métricas, sag, presets, limites |
| 5. Validação e normas | [`05-validacao-e-normas.md`](05-validacao-e-normas.md) | Erros × avisos, folgas, toe overlap, ISO 4210, EN 15194, ABNT/Inmetro, UCI |
| 6. Arquitetura e produto | [`06-arquitetura-e-produto.md`](06-arquitetura-e-produto.md) | Camadas, projeto JSON, exportações, fluxo de UX, épicos e critérios de aceite |

## Princípios transversais

1. **Fonte única de verdade:** parâmetros de geometria continuam em
   `PARAM_FIELDS`; qualquer novo dado (rodas, padrões, tubos, presets) deve ter
   um módulo de dados próprio, validado e testado.
2. **Separar entrada de derivado:** o usuário informa ângulos, stack/reach,
   comprimentos e padrões; cotas derivadas (trail, wheelbase, ETT, folgas) são
   calculadas e nunca digitadas.
3. **Erro bloqueia, aviso orienta:** geometria impossível ou padrão desconhecido
   é rejeitado (`ValueError`); folgas e recomendações de ajuste geram avisos
   com valor, limite e fonte.
4. **Faixas amplas com perfil de uso:** as faixas atuais (ex.: HTA 62–75°)
   cobrem estrada, pista, MTB e BMX; regras clássicas (ex.: trail 50–70 mm)
   viram **faixa recomendada por categoria**, não bloqueio global.
5. **Dados com data:** preços em BRL, valores de modelos comerciais e normas
   mudam. Onde isso importa, o dado carrega origem e data; a regra de engenharia
   não depende do preço.
6. **Incremental e testável:** cada épico em
   [`06-arquitetura-e-produto.md`](06-arquitetura-e-produto.md) tem critério de
   aceite verificável por teste de host e, quando tocar a GUI, smoke no Flatpak.

## Resumo do estado atual

| Pilar | Estado | Observação |
|---|---|---|
| Núcleo geométrico estático | **feito** | `geometry.py`, `bikefit.py`, `checks.py`, `dimensions.py`, `layers.py`, `details.py`, SVG/PDF/DXF, 3D, manequim |
| Sag e geometria dinâmica | **proposto** | Fórmula de pitch documentada; falta integrar ao motor e à GUI |
| Categorias e rodas | **parcial** | 10 presets de quadro e 15 presets de roda; faltam tabelas por tamanho, BMX Race, DJ, touring, fat, cargo, infantis |
| Padrões e interfaces | **parcial** | Listas nominais em `standards.py`; faltam cotas de caixa, rosca, engajamento, UDH e roteamento |
| Materiais e tubos | **proposto** | Nenhuma biblioteca de tubos/BOM no código; apenas perfis visuais |
| Fabricação (miter, gabaritos) | **proposto** | Nenhuma saída de molde de corte ou lista de corte |
| Cinemática de suspensão | **parcial** | Solver MIT em `src/bicicad/kinematics/solver.py`; sem GUI, presets, testes ou integração ao projeto |
| Validação e normas | **parcial** | Faixas, folga de pneu, toe overlap e orçamentos; faltam UDH, cabos, ISO/ABNT/UCI e severidade estruturada |
| Arquitetura e produto | **parcial** | 5 camadas já discerníveis no código; falta projeto JSON v2 e fluxo de comparação/lab |
| UX e exportação | **parcial** | 2D/3D, camadas, comparação por arquivo, SVG/PDF/DXF; faltam relatório HTML/CSV e PDF de setup |
