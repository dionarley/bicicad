# Manequim 1:1 com presets e bicicleta 3D construída — desenho

## Intenção

O 3D da Fase 1 entregou um bloqueio geométrico de cilindros e toros, e o
manequim do bike fit são duas polilinhas. Nenhum dos dois representa o
produto: falta silhueta de ciclista ajustável pelas medidas do fit e falta
construção de bicicleta (garfo de duas lâminas, pares de escoras, dropouts
com rasgo de eixo, tubos e componentes com forma).

O objetivo é entregar primeiro o **Bloco A** (manequim) e depois o **Bloco
B** (bicicleta 3D), mantendo o motor paramétrico, o fit e as verificações
existentes.

## Bloco A — manequim 1:1 com presets

- `bicicad.rider` gera uma silhueta fechada a partir de `FitResult` e
  `FitInput`: tronco/pelve, pescoço, cabeça, braços, mãos, coxas, pernas e
  pés.
- Âncoras obrigatórias: quadril, joelho, tornozelo, ombro e guidão são os
  pontos do fit. Cotovelo é derivado por junta de dois elos (ombro–mão) com
  leve flexão; cabeça e pé são derivados das medidas do ciclista.
- A silhueta é desenhada como união visual de partes: primeiro contorno
  grosso, depois preenchimento sólido por cima. No canvas fica atrás do
  quadro (`z=-1`); no SVG/PDF é emitida antes do quadro.
- Presets de ciclista (`RIDER_PRESETS`) preenchem altura, entreperna,
  ombros e pé; o restante do fit permanece editável. O combo mostra
  “Personalizado” quando qualquer campo é alterado à mão.
- A camada `bikefit` continua controlando a visibilidade do manequim.
- No 3D, um botão `Ciclista` liga/desliga um manequim volumétrico gerado
  dos mesmos pontos (entregue junto com o Bloco B, quando a malha 3D for
  reconstruída).

## Bloco B — bicicleta 3D construída

- Malha 3D em mm, X para frente, Y lateral (esquerda positivo), Z para cima.
- Quadro: tubos com seção e junções (caixa de direção, movimento central,
  tubo de selim, topo/down tube) sem duplicar o centro do tubo.
- Garfo: tubo de direção, coroa e duas lâminas laterais afastadas, cada uma
  chegando ao seu dropout.
- Traseira: dois pares de escoras (chainstays e seatstays) laterais, do
  movimento central / tubo de selim até os dropouts.
- Dropouts: placas extrudadas com rasgo aberto em U para o eixo da roda;
  nenhuma face atravessa o rasgo.
- Rodas: pneu toroidal, aro com perfil, cubo, raios; eixo atravessando o
  rasgo do dropout.
- Componentes: selim e guidão com forma (não caixas), mesa, canote,
  pedivela, pedais e coroa.
- `build_model(geom, fit=None, show_rider=False)` mantém compatibilidade;
  `Model3D.parts()` inclui `rider` quando o ciclista está ligado.
- Visualizador: `View3D` ganha um botão `Ciclista` (checkable) que
  reconstrói a malha e mantém a órbita/zoom.

## Não-objetivos

- Não é um modelo de fabricação (sem solda, rosca, raio real de furo).
- Não adiciona Qt3D/QtQuick3D nem dependências novas ao Flatpak.
- Não altera o cálculo do bike fit nem as faixas de validação.

## Critérios de aceite

- Testes provam âncoras 1:1 da silhueta, todos os presets válidos,
  presets refletidos no fit e retorno a “Personalizado” após edição.
- SVG/PDF contêm a silhueta preenchida e o canvas a desenha atrás do quadro.
- Testes 3D provam lâminas/escoras laterais (`|y| > 0`), dropouts com
  rasgo aberto, rodas com raios e ciclista opcional.
- Nenhum preset de quadro atual quebra as verificações existentes.
- Suíte host, testes GUI no Flatpak, build local e smoke passam; screenshots
  2D e 3D revisados.
