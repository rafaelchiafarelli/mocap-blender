# SMC-PAD no Blender — regras em vigor (add-on control_surface 0.1.76)

As regras ficam em `mappings/m_vave_smc_pad.json`, na parte `pads`. Mude lá e faça
Disconnect e Connect. Uma regra errada dá um erro claro ao conectar.

Ao conectar, o add-on põe o aparelho no **preset 1** e os knobs em relativo. Ao
desconectar, devolve cores, knobs e preset. Nada fica gravado ao desligar o aparelho.

## Bancos do preset 1

| Banco | Papel | Aceita guardar |
|---|---|---|
| 1, 4, 5, 6 | objetos | tudo, menos câmera e luz |
| 2 | câmeras | câmera |
| 3 | luzes | luz |
| 7 | (modificadores: tarefa 19) | — |
| 8 | livre | — |

Os bancos 7 e 8, e os presets 2 a 8, ficam como estão no aparelho.

## Gestos

| Gesto | O que faz |
|---|---|
| **toque** | o objeto do pad vira o **alvo** (não seleciona nada). Uma câmera alvo é a **câmera em preparo** da mesa de corte do 4-Mix (deck D: o 3 e o crossfader cortam para ela) |
| **segurar 0,5 s** | guarda o objeto selecionado no pad; sem nada selecionado, esvazia o pad |
| **dois toques** (banco 2) | a câmera vira a câmera da cena |
| **dois pads apertados juntos** | os dois viram alvo |

## Cores

| Cor | Significado |
|---|---|
| apagado | vazio |
| azul / amarelo / branco | câmera / luz / objeto |
| forte | é o alvo |
| médio | está selecionado no Blender |
| fraco | guardado |
| piscando | tem keyframe neste quadro |
| vermelho fraco | o objeto guardado foi apagado da cena |

O alvo aparece no painel em "acts on". Os knobs e os cinco botões (◀ ▶ PLAY PAUSE
GRAVAR) ainda não fazem nada: tarefa 18.

## Janela do SMC-PAD (0.1.75)

O botão de janela na caixa do SMC-PAD (painel DJ-Tech) abre uma janela desenhada como o
aparelho. No alto: preset, banco (e o papel dele) e o alvo. Os 16 pads aparecem na
**cor que o add-on manda para o aparelho** (piscando quando pisca), com o nome do objeto
guardado, "empty" ou "deleted", e o papel do banco embaixo. Pads de um banco sem regra
ficam apagados. Os knobs e os cinco botões aparecem como livres até a tarefa 18.
A ordem dos pads na janela (1–4 em cima) ainda precisa ser conferida com o aparelho.

