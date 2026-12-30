# bicicad

CAD paramétrico 2D para projeto de quadros de bicicleta.

Versão: MVP (Minimum Viable Product)  
Licença: MIT  
Linguagem: Python 3  
Saída: SVG 2D (plano lateral e superior), DXF (planejado)

## O que faz

Recebe parâmetros de geometria do quadro (ângulos, comprimentos, stack/reach)
e gera desenhos técnicos 2D em SVG, prontos para oficina ou fabricação.

## Como executar

```bash
# Cria ambiente virtual
python3 -m venv .venv
source .venv/bin/activate

# Instala dependências (apenas para dev/testes)
pip install -e .

# Executa o gerador de exemplo
python -m bicicad
```

O resultado será gravado em `output/frame_side.svg`.

## Estrutura

```
bicicad/
├── LICENSE
├── README.md
├── pyproject.toml
├── specs/
│   └── geometria.md
└── src/
    └── bicicad/
        ├── __init__.py
        ├── geometry.py   # cálculo de nós e tubos do quadro
        ├── svg_export.py # geração de arquivos SVG
        └── main.py       # ponto de entrada e exemplo
```

## Próximos passos (pós-MVP)

- Interface gráfica (PySide6/tkinter)
- Import/export DXF
- Biblioteca de componentes (movimento central, direção, dropouts)
- Visualização 3D (Open CASCADE ou FreeCAD como backend)
