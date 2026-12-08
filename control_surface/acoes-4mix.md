# DJ-Tech 4-Mix no Blender — ações (add-on control_surface 0.1.79)

Atualizado em 2026-11-29 (Arduino, painel e telas). "Object" e "Edit" indicam o modo do Blender em que a
ação funciona; "—" = sem efeito nesse modo.

## Fileira de cima

| # | Controle | Ação | LED | Object | Edit |
|---|---|---|---|---|---|
| 1 | S1 PLAY | Object Mode | pisca enquanto está em Object Mode | ✔ | ✔ |
| 2 | S2 PLAY | Edit Mode | pisca enquanto está em Edit Mode | ✔ | ✔ |
| 3 | A | alterna ortográfica ↔ perspectiva (da câmera → ortográfica) | sem LED | ✔ | ✔ |
| 4 | B | perspectiva | sem LED | ✔ | ✔ |
| 5 | C | Frame All | sem LED | ✔ | ✔ |
| 6 | D | Frame Selected | sem LED | ✔ | ✔ |
| 7 | CUE A | vista Front; de novo → Back | aceso em Front, piscando em Back, apagado fora | ✔ | ✔ |
| 8 | CUE B | vista Top; de novo → Bottom | aceso em Top, piscando em Bottom, apagado fora | ✔ | ✔ |
| 9 | CUE C | vista Right; de novo → Left | aceso em Right, piscando em Left, apagado fora | ✔ | ✔ |
| 10 | CUE D | liga/desliga a vista da câmera | aceso na vista da câmera | ✔ | ✔ |
| 11 | Encoder (PRESS TO ENTER), girar | zoom; na vista da câmera: câmera para frente/trás (dolly) | — | ✔ | ✔ |
| 12 | Encoder, apertar | — (a vista da câmera foi para o CUE D) | — | | |
| 13 | S1 VOL | tamanho do passo do platter: 1–10 cm (mover, vista, câmera), 1–10 % (scale), 1–10° (rotação); 1 até ser mexido | — | ✔ | ✔ |
| 13b | S2 VOL | tamanho da grade do Blender (grid scale de todas as 3D Views): 1 mm (embaixo) a 10 m (em cima), em passos 1-2-5 (1, 2, 5 mm, 1, 2, 5 cm …); aparece "grid: 50 cm" por 1,5 s; a grade não muda até o fader ser mexido. É a grade do snap de grade, do Cursor/Selection to Grid e do snap do próprio Blender | — | ✔ | ✔ |
| 14 | C FILTER (depois de passar pelo centro) | seleciona um objeto na ordem do Outliner, proporcional ao curso do knob | — | ✔ | — |

## Deck A (lado esquerdo)

| # | Controle | Ação | LED | Object | Edit |
|---|---|---|---|---|---|
| 15 | IN | abre o menu Add (o mesmo do Shift+A, na janela do 4-Mix com os ícones do Blender); com o menu aberto: entra no submenu ou insere o item no 3D Cursor e abre na hora a **configuração do objeto** (15b) | aceso com o menu aberto | ✔ | ✔ (menu de malha) |
| 15b | IN / platter / OUT / SYNC, configuração aberta | a configuração do objeto recém-adicionado (a mesma da caixa "Add Cylinder" do Blender: vértices, raio, profundidade…), na janela do 4-Mix: o platter anda pelos campos; IN edita, o platter muda o valor, IN guarda (OUT desfaz a edição); OUT ou SYNC fecham e o objeto fica. O objeto é refeito a cada mudança, no mesmo lugar. Também com o mouse na janela. A caixa "Add …" do Blender passa a ser a desse objeto (o bug do objeto que sumia) | IN aceso (piscando editando), OUT piscando | ✔ | ✔ |
| 16 | Platter esquerdo, menu aberto | anda pelos itens (~14 pulsos por item) | — | ✔ | ✔ |
| 17 | OUT, menu aberto | toque curto: volta um nível (no primeiro nível, fecha); segurado 0,5 s: fecha | pisca enquanto o menu está aberto | ✔ | ✔ |
| 17b | SYNC (deck A), menu aberto | fecha o menu de qualquer nível | aceso com o menu aberto | ✔ | ✔ |
| 17c | 1 / 2 / 3 / 4 (deck A) | move o 3D Cursor como o deck C move um objeto (task 56): 1 = livre (segue o mouse no plano da vista), 2/3/4 = preso em X / Y / Z; o mouse e o platter esquerdo movem; durante o movimento outro número troca o eixo e o mesmo número não faz nada; CUP, CUE, PLAY/PAUSE (com ou sem SHIFT) ou IN (menu Add) encerram onde está; com o menu Add ou a configuração aberta não fazem nada | aceso o número do eixo em andamento | ✔ | ✔ |
| 17d | SYNC (deck A), cursor andando (1–4 ou escolha de vértice do CUP) | **grava** a posição do cursor; o movimento continua dali | aceso só quando o cursor saiu da posição gravada; pisca 3 vezes ao gravar (task 57) | ✔ | ✔ |
| 17e | OUT (deck A), cursor andando | **sai e abandona**: o cursor volta para a última posição gravada (o começo, se não apertou SYNC) e o movimento termina | piscando enquanto o cursor anda | ✔ | ✔ |
| 17n | VINYL MODE do lado esquerdo (deck A ou C, Object e Edit) | snap (o imã do Blender, Shift+Tab): desligado → **A, grade** → **B, geometria** → desligado. Grade: mover cai na grade do Blender (S2 VOL); escalar em passos de 10 × o passo do S1 VOL (0,1–1,0); o platter do cursor anda na grade. Geometria: o objeto (ou o vértice, no Edit) gruda no vértice/aresta/face de outro objeto embaixo do mouse; o botão 1 leva o cursor ao vértice/aresta/face embaixo do mouse. Vale também para o G/S do teclado. Durante o mover/escalar aparece uma marca laranja: um anel com VERTEX/EDGE/FACE no alvo e um ponto no canto que gruda (o canto mais perto do mouse na tela), ou "snap: grid 50 cm" (o tamanho) embaixo à esquerda | aceso = grade, piscando = geometria | ✔ | ✔ |
| 17f0 | Platter esquerdo, cursor andando | empurra o cursor pelo passo do S1 VOL (no eixo; livre = horizontal da vista); com o snap de grade, cai na grade do S2 VOL | — | ✔ | ✔ |
| 17f | SYNC (menu fechado, cursor parado) | Cursor to Selected: o cursor vai para o centro da seleção | aceso 1 s | ✔ | ✔ |
| 17g | CUP | Cursor to Active: o cursor vai para o objeto ativo (Edit: vértice ativo). **CUP de novo enquanto ele está aceso (3 s)**: escolher vértice — o platter esquerdo leva o cursor de um vértice ao vizinho (~14 pulsos cada); SYNC grava o vértice, OUT volta o cursor para o vértice gravado e encerra (task 56: o CUP não encerra mais) | aceso 3 s; piscando escolhendo vértice | ✔ | ✔ |
| 17h | CUE | Cursor to Grid: o cursor vai para o ponto da grade mais próximo (grade do Blender: o tamanho do S2 VOL, 1 m se não mexido) | aceso 1 s | ✔ | ✔ |
| 17i | PLAY/PAUSE | Cursor to World Origin: o cursor volta para (0, 0, 0) | aceso 1 s | ✔ | ✔ |
| 17j | SHIFT + SYNC | Selection to Cursor: cada selecionado vai para o cursor (todos no mesmo ponto) | aceso 1 s | ✔ | ✔ |
| 17k | SHIFT + CUP | Selection to Active: os selecionados vão para o objeto ativo | aceso 1 s | ✔ | ✔ |
| 17l | SHIFT + CUE | Selection to Grid: cada selecionado vai para o ponto da grade mais próximo | aceso 1 s | ✔ | ✔ |
| 17m | SHIFT + PLAY/PAUSE | Selection to Cursor (Keep Offset): a seleção vai em bloco, o centro dela no cursor | aceso 1 s | ✔ | ✔ |

## Deck C (lado esquerdo)

| # | Controle | Ação | LED | Object | Edit |
|---|---|---|---|---|---|
| 18a | SYNC, com mover / escalar / girar em andamento | **grava** a posição atual; a operação continua dali (task 56) | aceso só quando o mouse ou o platter tiraram o objeto da posição gravada; pisca 3 vezes ao gravar e volta ao estado (task 57) | ✔ | ✔ |
| 18b | OUT (deck C), ferramenta ligada (mover / escalar / girar em andamento, ou RE / IN aceso) | **sai e abandona**: volta para a última posição gravada (o começo, se não apertou SYNC) e desliga a ferramenta (task 56) | piscando enquanto a ferramenta está ligada | ✔ | ✔ |
| 18 | SYNC, sem operação em andamento | apagado → aceso → piscando → apagado; ligar desliga as outras ferramentas | aceso / piscando | ✔ | ✔ |
| 19 | Platter esquerdo, SYNC aceso | sobe/desce a vista (na vista da câmera: a câmera) | — | ✔ | ✔ |
| 20 | Platter esquerdo, SYNC piscando | vista para esquerda/direita (na vista da câmera: a câmera) | — | ✔ | ✔ |
| 21 | RE (scale) | 1º toque: começa um scale livre (botão 1 aceso); 2º: liga a cage; 3º: desliga | aceso ligado; piscando com cage | ✔ objetos | ✔ vértices |
| 22 | IN (rotação) | o mesmo ciclo do RE, para rotação | aceso ligado; piscando com cage | ✔ objetos | ✔ vértices |
| 23 | 1 / 2 / 3 / 4 | grab livre / X / Y / Z (com RE ou IN ligado: scale ou rotação nesse eixo); mesmo botão de novo não faz nada (na rotação: liga / desliga o modo 90°, ver 24b); outro número troca o eixo (na rotação, volta para a posição gravada); o mouse funciona como no G/S/R; só o SYNC grava e só o OUT sai (task 56) | aceso enquanto a operação roda | ✔ objetos | ✔ vértices |
| 24 | Platter esquerdo, durante um grab | empurra pelo passo do S1 VOL (move no eixo; livre = horizontal da vista; scale; rotação) | — | ✔ | ✔ |
| 24b | 1 / 2 / 3 / 4, 2º clique durante uma rotação | modo 90° ("tombo"): o objeto volta para a posição do começo da rotação (ou do último SYNC) e o mouse é ignorado — IN, 2, 2 deixa o objeto onde estava; cada ¼ de volta do platter = exatamente ±90° a partir dali; outro número troca o eixo mantendo o modo 90° e volta para a posição gravada (o novo eixo começa em 0°); 3º clique desliga o modo 90° e a rotação continua livre de onde está (task 56) | o número pisca no modo 90° | ✔ | ✔ |
| 25 | SHIFT + platter esquerdo, cage ligada | troca o ponto fixo entre os 27 pontos da caixa (centro, faces, arestas, cantos); uma volta passa por todos; caixa e ponto desenhados no viewport | — | ✔ | ✔ (caixa dos vértices) |
| 26 | CUP | Object: Clear Location. Edit: **Extrude** e já entra num grab ao longo da normal (mouse + platter); CUP de novo confirma; SYNC ou clique gravam; OUT volta (a geometria extrudada fica) | Object: aceso 2 s se funcionou. Edit: aceso durante o extrude | ✔ | ✔ |
| 27 | CUE | Object: Clear Rotation. Edit: **Inset** (1 cm); o platter ajusta a espessura; CUE de novo termina | Object: aceso 2 s. Edit: aceso ajustando | ✔ | ✔ |
| 28 | PLAY/PAUSE | Object: Clear Scale. Edit: **Bevel** (1 cm, 1 segmento); platter = largura, SHIFT + platter = segmentos; PLAY de novo termina | Object: aceso 2 s. Edit: aceso ajustando | ✔ | ✔ |
| 29 | SHIFT + CUP | Object: Apply Location. Edit: **Loop Cut** no anel da aresta ativa (ou primeira selecionada); platter = número de cortes; SHIFT + CUP de novo termina | Object: aceso 2 s. Edit: piscando ajustando | ✔ | ✔ |
| 30 | SHIFT + CUE | Object: Apply Rotation. Edit: **Subdivide** | aceso 2 s se funcionou | ✔ | ✔ |
| 31 | SHIFT + PLAY/PAUSE | Object: Apply Scale. Edit: **Merge at Center** | aceso 2 s se funcionou | ✔ | ✔ |
| 32 | OUT (decks A, B e C, sem menu aberto, sem ferramenta ligada nem cursor andando) | 1º toque arma a deleção (vale para os decks A, B e C: arma num, apaga em outro; com um menu aberto, o OUT de A/B fica no menu e o de C não faz nada; o OUT do deck D termina o plano, ver 33d1); 2º toque apaga a seleção (Edit: vértices/arestas/faces pelo modo de seleção). Desarma sozinho depois de 5 s, ou ao apertar qualquer outra tecla (de qualquer deck, inclusive o OUT do deck D), mudar a seleção ou o modo, ou ligar outra ferramenta. Confirma antes um grab em andamento | pisca rápido enquanto armado; aceso 2 s depois de apagar | ✔ objetos | ✔ |

| 32b | VINYL MODE (deck C) | o snap, igual ao 17n (o VINYL não depende do deck) | aceso = grade, piscando = geometria | ✔ | ✔ |

## Deck B (lado direito)

| # | Controle | Ação | LED | Object | Edit |
|---|---|---|---|---|---|
| 33a | IN | abre o menu do Properties (na janela do 4-Mix; abas e painéis na mesma ordem do Properties; IN numa lista de opções, como Render Engine, mostra as opções e IN escolhe) com as abas do Properties do Blender, na mesma ordem e só as que existem para o objeto (Render, Output, View Layer, Scene, World, Collection, Object, Modifiers, Particles, Physics, Constraints, Mesh/Camera/Light…, Material, Texture); com o menu aberto: entra no nível, executa a ação, liga/desliga, ou começa a editar um número/lista; IN de novo mantém o valor | aceso com o menu aberto; piscando editando | ✔ | ✔ |
| 33b | Platter direito, menu aberto | anda pelas linhas (~14 pulsos por linha); editando: muda o valor (o passo do próprio Blender para aquele campo — ex.: 1 mm na lente, 0,01 no roughness — vezes 1 a 10 pelo S1 VOL; ângulos 1–10°; inteiros e listas a cada ~14 pulsos) | — | ✔ | ✔ |
| 33c | OUT, menu aberto | toque curto: editando, volta o valor anterior; senão, volta um nível (no primeiro nível, fecha). Segurado 0,5 s: fecha | pisca com o menu aberto | ✔ | ✔ |
| 33c2 | SYNC (deck B), menu aberto | fecha o menu de qualquer nível | aceso com o menu aberto | ✔ | ✔ |
| 33j | Janela do 4-Mix | abre sozinha quando o menu do Properties (IN deck B) ou o Add (IN deck A) abre, e fecha quando os dois fecham; desenhada pelo próprio Blender (ícones, dropdowns, checkboxes, sliders, gráficos de curva), cursor em vermelho, sem cabeçalho, do tamanho do nível; reabre onde você a deixou | — | ✔ | ✔ |
| 33k | Mouse na janela do 4-Mix | clicar numa linha = IN; os campos (checkbox, slider, lista, curva) mudam direto; ← = OUT, ✕ = SYNC | — | ✔ | ✔ |
| 33l | Clicar fora da janela do 4-Mix (no Blender ou em outro programa) | fecha os menus, como o SYNC (uma edição em andamento volta ao valor anterior); o clique também vale onde caiu; passar o mouse fora ou Alt+Tab não fecha. A janela fica por cima dos outros programas enquanto está aberta | — | ✔ | ✔ |
| 33d | Modifiers › Add Modifier | o menu Add Modifier do Blender (Edit / Generate / Deform / …); IN no modificador adiciona e volta para a lista | — | ✔ | ✔ |
| 33e | Modifiers › (um modificador) | os campos do modificador com o valor ao lado, e Apply / Delete; o Properties de verdade vai para a aba Modifiers com esse painel aberto | — | ✔ | ✔ |
| 33f | Constraints › Add Constraint / (uma constraint) | igual aos modificadores: adicionar, campos (alvo, influência…), Apply / Delete | — | ✔ | ✔ |
| 33g | Physics | os botões (Cloth, Collision, Rigid Body…) adicionam a física; depois aparecem os campos dela | — | ✔ | ✔ |
| 33h | Material / World › Surface | as entradas do shader ligado à saída (Base Color, Roughness, Metallic…; no World: Color, Strength) | — | ✔ | ✔ |
| 33i | Listas e escolhas (vertex groups, UV maps, slots, Active Material, World…) | IN numa linha da lista a torna ativa; nas escolhas, IN escolhe o datablock ou "New" cria um | — | ✔ | ✔ |

## Deck D (lado direito): mesa de corte

Desde 0.1.72 (epic direction, tarefa 2). Um **plano** é um marcador da timeline
ligado a uma câmera (o corte de câmera do próprio Blender): vai do marcador até o
quadro antes do próximo (o último, até o fim da cena). A **câmera em preparo** é a
câmera escolhida no SMC-PAD (toque num pad do banco 2). Vale em Object e Edit.

| # | Controle | Ação | LED | Object | Edit |
|---|---|---|---|---|---|
| 33d1 | OUT | o plano atual **termina neste quadro** (o próximo corte vai para o quadro seguinte; no último plano, o fim da cena). Não apaga nada | aceso 1 s se funcionou | ✔ | ✔ |
| 33d2 | IN | o plano atual **começa neste quadro** (o marcador dele vem para cá, sem passar dos vizinhos) | aceso 1 s se funcionou | ✔ | ✔ |
| 33d3 | PLAY/PAUSE | play / pause do Blender (parar deixa o quadro onde está) | aceso tocando | ✔ | ✔ |
| 33d4 | CUE | volta ao início do plano atual | aceso no primeiro quadro de um plano | ✔ | ✔ |
| 33d5 | RE | loop do plano: o intervalo de preview da cena = o plano atual, e acompanha quando o quadro vai para outro plano; de novo: desliga (desligar o preview no Blender também desliga) | pisca com o loop ligado | ✔ | ✔ |
| 33d6 | 1 / 2 | plano anterior / seguinte (o início dele); nada depois do último ou antes do primeiro | — | ✔ | ✔ |
| 33d7 | 3 | **corta aqui** para a câmera em preparo (um corte já neste quadro troca de câmera; um marcador sem câmera aqui ganha a câmera). Sem câmera em preparo: nada, o painel diz por quê | aceso enquanto há câmera em preparo; aceso 1 s ao cortar | ✔ | ✔ |
| 33d8 | 4 | 1º toque arma apagar o corte que abre o plano atual (o plano junta com o anterior); 2º toque apaga. Desarma em 5 s ou com qualquer outra tecla | pisca rápido armado; aceso 2 s depois de apagar | ✔ | ✔ |
| 33d9 | Platter direito | anda na timeline quadro a quadro (4 pulsos por quadro, ~100 quadros por volta); para o play | — | ✔ | ✔ |
| 33d10 | SHIFT + platter direito | anda plano a plano (~14 pulsos por plano) | — | ✔ | ✔ |
| 33d11 | SYNC, CUP | livres | — | | |
| 33d12 | **Crossfader** (qualquer deck) | **corte**: passar do meio para o outro lado corta para a câmera em preparo no quadro atual (como o 3). Perto do meio não faz nada, então o tremor parado não corta. Depois de ligar, a primeira posição só diz de que lado ele está. Sem câmera em preparo, ou se ela já está no ar: nada, o painel diz por quê | — | ✔ | ✔ |

Cada mudança nos planos (IN, OUT, 3, 4, RE) é um passo de undo.

### Teste no aparelho e mudanças pedidas (Rafael, 2026-12-06)

Ainda **não implementado**: a tabela acima é o que a 0.1.79 faz. O design completo
(arquivos do filme, integrador, edição não linear em dois níveis, a proposta de
cada tecla) está em `initiatives/editing/design-2026-12-07.md`; as tarefas no épico
`control-surface/editing-desk` e na initiative `editing`.

| O quê | Situação |
|---|---|
| Platter e SHIFT + platter (33d9, 33d10) | testados no aparelho: **funcionam bem, ficam como estão** |
| Crossfader (33d12) | **não é importante agora**: fica como está, sem prioridade |
| **D FILTER** | vira o **seletor de câmeras** (como o C FILTER escolhe objetos, linha 14): girar passa pelas câmeras da cena |
| **1, 2, 3, 4** | **quatro câmeras**, uma por tecla (hoje: plano anterior / seguinte, cortar, apagar) |
| Câmera do próximo corte | escolhida **no próprio controlador**, não com Pin selection no painel do Blender (o jeito atual ficou estranho) |
| Selecionar o deck D (chave do lado direito em D) | **abre o monitor de corte** |
| IN / OUT / SYNC e RE / CUP / CUE | **lógica a definir** com Rafael |
| **S3 PLAY** (hoje livre; S1 = Object Mode, S2 = Edit Mode) | ativa o **modo "edição"** (montagem), ao lado dos modos de modelagem: o que ele liga está em discussão |
| Montagem em camadas (como no Premiere) | em discussão: o Video Sequencer do Blender (canais, scene strips, Multicam Selector) |

## Decks B e D (direito)

| # | Controle | Ação | LED | Object | Edit |
|---|---|---|---|---|---|
| 33 | VINYL MODE do lado direito (deck B ou D) | Edit: modo de seleção vértice → aresta → face. Object: liga/desliga Orbit Around Selection | Edit: apagado = vértice, aceso = aresta, piscando = face. Object: pisca com o Orbit ligado | ✔ | ✔ |

## Regras gerais

| # | Regra |
|---|---|
| 34 | Uma ferramenta por deck: SYNC, mover, scale e rotação não ficam ligados juntos; ligar uma desliga as outras e confirma a operação em andamento onde está (também o movimento do cursor do deck A). |
| 35 | Scale e rotação continuam ligados depois que a operação termina, até mudar a seleção de objetos, apertar o botão de novo ou trocar de ferramenta. |
| 36 | Grab (objeto e cursor): clique esquerdo ou Enter = SYNC (grava); botão direito ou Esc = OUT (volta para a última posição gravada e sai). |
| 37 | Center tap: os FILTER e os knobs HI/MID/LOW só passam a funcionar depois de chegar ao centro. |
| 38 | LEDs mostram o estado do Blender (mudar pelo teclado também muda o LED); o LED de um botão é reenviado depois de cada toque. |
| 39 | Troca de deck: os LEDs daquele deck acendem um por um e voltam ao estado. |
| 40 | Connect: animação de abertura com todos os LEDs (~1,3 s). |
| 41 | Dois Blenders abertos: cada controlador pertence ao último Blender em que se clicou; o outro mostra "Standby" na caixa daquele controlador. |
| 42 | Painel DJ-Tech (barra lateral N): uma caixa por controlador (4-Mix, Arduino) com status, decks/SHIFT, passo, estado das ferramentas, último erro e botão Debug log (grava em %TEMP%\control_surface_midi.log). Veja "Painel e telas" abaixo. |

## Sem função ainda

| # | Controle |
|---|---|
| 43 | Platter direito com o deck B e o menu fechado |
| 44 | A, B e D FILTER; knobs HI, MID, LOW |
| 45 | Deck A: RE e os outros SHIFT; deck B exceto IN, OUT, platter e VINYL MODE; deck D: SYNC, CUP e os outros SHIFT |
| 47 | Deck C: SHIFT + os outros botões |

## Ferramentas de desenho do Blender (referência para planejar)

Todas as ferramentas de edição de malha do Edit Mode que não são
modificadores. **4-Mix**: ✔ = já tem controle (o número da tabela acima);
— = ainda não. **Prioridade**: em branco, para o Rafael marcar. Lista
escrita de memória em 2026-11-23: conferir nomes e atalhos no Blender 5.2.2.

### Criar geometria nova

| # | Ferramenta | Atalho / menu | O que faz | 4-Mix | Prioridade |
|---|---|---|---|---|---|
| D1 | Extrude Region | E | puxa a seleção criando faces novas | ✔ 26 (ao longo da normal) | |
| D2 | Extrude Along Normals | Alt+E | cada face sai pela própria normal, juntas | — | |
| D3 | Extrude Individual Faces | Alt+E | cada face sai separada | — | |
| D4 | Extrude Manifold | barra de ferramentas | extrude que corta/funde a geometria vizinha | — | |
| D5 | Extrude to Cursor | Ctrl + botão direito | cria um vértice/aresta/face onde se clica: desenhar ponto a ponto | — | |
| D6 | Extrude Vertices / Edges | E com vértice/aresta | puxa um vértice ou aresta solta | — | |
| D7 | Add (primitivas na malha) | Shift+A | cubo, círculo, plano… dentro da malha em edição | ✔ 15 | |
| D8 | Duplicate | Shift+D | copia a seleção e já move | — | |
| D9 | Fill / New Edge-Face from Vertices | F | liga vértices com aresta ou face | — | |
| D10 | Grid Fill | Face › Grid Fill | preenche um contorno com grade de quads | — | |
| D11 | Fill (triângulos) | Alt+F | preenche um contorno com triângulos | — | |
| D12 | Beautify Faces | Face › Beautify | reorganiza triângulos | — | |
| D13 | Bridge Edge Loops | Edge › Bridge | liga dois contornos com faces | — | |
| D14 | Spin / Spin Duplicates | barra / Mesh › Spin | revolução em volta do 3D Cursor | — | |
| D15 | Screw | Edge › Screw | hélice a partir de um perfil | — | |
| D16 | Poly Build | barra de ferramentas | desenha faces direto com clique e arrasto | — | |
| D17 | Solidify Faces | Face › Solidify | dá espessura (ferramenta, não o modificador) | — | |
| D18 | Wireframe | Face › Wireframe | troca as faces por um aramado com espessura | — | |
| D19 | Convex Hull | Mesh › Convex Hull | casca em volta dos vértices | — | |

### Cortar e subdividir

| # | Ferramenta | Atalho / menu | O que faz | 4-Mix | Prioridade |
|---|---|---|---|---|---|
| D20 | Loop Cut and Slide | Ctrl+R | corte em anel | ✔ 29 | |
| D21 | Offset Edge Loops Slide | Edge › Offset Edge Slide | dois anéis paralelos a uma aresta | — | |
| D22 | Subdivide | Edge › Subdivide | divide as arestas selecionadas | ✔ 30 | |
| D23 | Subdivide Edge-Ring | Edge › Subdivide Edge-Ring | divide um anel de arestas | — | |
| D24 | Un-Subdivide | Edge › Un-Subdivide | desfaz uma subdivisão | — | |
| D25 | Knife | K | corta desenhando com o mouse | — | |
| D26 | Knife Project | Mesh › Knife Project | corta com o contorno de outro objeto | — | |
| D27 | Bisect | Mesh › Bisect | corta por um plano | — | |
| D28 | Connect Vertex Path | J | liga vértices com arestas cortando as faces | — | |
| D29 | Connect Vertex Pairs | Vertex › Connect Pairs | liga pares de vértices | — | |
| D30 | Poke Faces | Face › Poke | vértice no centro de cada face | — | |
| D31 | Triangulate | Ctrl+T | faces viram triângulos | — | |
| D32 | Tris to Quads | Alt+J | triângulos viram quads | — | |
| D33 | Inset | I | face menor dentro da face | ✔ 27 | |
| D34 | Bevel (arestas) | Ctrl+B | chanfra arestas | ✔ 28 | |
| D35 | Bevel (vértices) | Ctrl+Shift+B | chanfra vértices | — | |

### Combinar (union)

| # | Ferramenta | Atalho / menu | O que faz | 4-Mix | Prioridade |
|---|---|---|---|---|---|
| D36 | Intersect (Boolean) | Face › Intersect (Boolean) | Union / Difference / Intersect entre partes da malha, sem modificador | — | |
| D37 | Intersect (Knife) | Face › Intersect (Knife) | só corta onde as partes se cruzam | — | |
| D38 | Weld Edges into Faces | Face › Weld Edges into Faces | solda arestas soltas nas faces | — | |
| D39 | Merge At Center | M | junta no centro | ✔ 31 | |
| D40 | Merge At Cursor / Collapse / At First / At Last | M | junta no cursor, por grupo, no primeiro/último | — | |
| D41 | Merge By Distance | M | remove vértices duplicados | — | |
| D42 | Join (Object Mode) | Ctrl+J | junta objetos numa malha só | — | |

### Separar e rasgar

| # | Ferramenta | Atalho / menu | O que faz | 4-Mix | Prioridade |
|---|---|---|---|---|---|
| D43 | Rip | V | rasga nos vértices selecionados | — | |
| D44 | Rip Fill / Rip and Extend | Alt+V | rasga e preenche / estende | — | |
| D45 | Split | Y | solta a seleção do resto (mesmo objeto) | — | |
| D46 | Edge Split | Edge › Edge Split | separa ao longo das arestas | — | |
| D47 | Separate | P | a seleção vira outro objeto | — | |

### Mover e deformar dentro da malha

| # | Ferramenta | Atalho / menu | O que faz | 4-Mix | Prioridade |
|---|---|---|---|---|---|
| D48 | Grab / Rotate / Scale | G / R / S | com eixos, cage, 90° e snap | ✔ 21–24b | |
| D49 | Edge Slide / Vertex Slide | G G | desliza ao longo das arestas | — | |
| D50 | Shrink/Fatten | Alt+S | move pelas normais | — | |
| D51 | Push/Pull | Mesh › Transform | aproxima/afasta do centro | — | |
| D52 | To Sphere | Shift+Alt+S | arredonda a seleção | — | |
| D53 | Shear / Bend / Warp | Mesh › Transform | cisalha / dobra / enrola | — | |
| D54 | Randomize | Mesh › Transform | desloca ao acaso | — | |
| D55 | Smooth Vertices / Smooth Laplacian | Vertex › Smooth | suaviza | — | |
| D56 | Rotate Edge CW / CCW | Edge › Rotate Edge | gira a aresta entre duas faces | — | |
| D57 | Mirror / Symmetrize | Ctrl+M / Mesh › Symmetrize | espelha / copia um lado no outro | — | |

### Apagar e limpar

| # | Ferramenta | Atalho / menu | O que faz | 4-Mix | Prioridade |
|---|---|---|---|---|---|
| D58 | Delete | X | vértices, arestas, faces, só arestas e faces, só faces | ✔ 32 | |
| D59 | Dissolve | Ctrl+X / X | vértices, arestas, faces, Limited Dissolve, Edge Loops | — | |
| D60 | Clean Up | Mesh › Clean Up | Delete Loose, Decimate, Degenerate Dissolve, Make Planar, Split Non-Planar/Concave, Fill Holes | — | |

### Normais e marcações (não criam forma)

| # | Ferramenta | Atalho / menu | O que faz | 4-Mix | Prioridade |
|---|---|---|---|---|---|
| D61 | Recalculate Normals / Flip | Shift+N / Alt+N | acerta o lado de fora das faces | — | |
| D62 | Shade Smooth / Flat | menu Face | sombreamento liso / facetado | — | |
| D63 | Mark Seam / Sharp / Crease | Ctrl+E | marcações para UV, sombreamento, subdivisão | — | |

## Menus flutuantes do Blender (referência)

| # | Tipo | Onde aparece | Exemplos |
|---|---|---|---|
| F1 | Pie menu | em volta do mouse; escolhe-se arrastando na direção | Z sombreamento, ~ vistas, Shift+S snap/cursor, Ctrl+Tab modos |
| F2 | Menu pop-up | onde o mouse está | botão direito (contexto), Shift+A Add, Ctrl+V/E/F Vertex/Edge/Face, Alt+E Extrude, M Merge, X Delete, Q Favoritos, F3 busca |
| F3 | Gizmo | perto do objeto, com uma ferramenta da barra ativa | "+" do Extrude, setas do Spin, setas e anéis do Move/Rotate |
| F4 | Adjust Last Operation | canto inferior esquerdo, depois de um comando (F9) | número de cortes, espessura, segmentos do último comando |
## Arduino Micro (controles globais, sem LEDs)

Mapeamento de 2026-11-29 (0.1.63, Rafael). Gire os encoders devagar: o firmware
perde pulsos quando gira rápido (um passo = 4 mensagens líquidas).

| # | Controle | Ação | Comando |
|---|---|---|---|
| A1 | ENC 1, girar | avança / retrocede 1 segundo em quadros (fps da cena); para no início ou no fim | `second_step(±1)` |
| A2 | ENC 1, apertar | sem ação | — |
| A3 | ENC 2, girar | próxima / anterior marcação (Marker); sem marcação desse lado, vai ao fim / início | `marker_step(±1)` |
| A4 | ENC 2, apertar | interpolação das chaves: Constant → Linear → Bézier → Constant | `interpolation_cycle()` |
| A5 | ENC 3, girar | pausa se estiver tocando e avança / retrocede 1 quadro | `frame_step(±1)` |
| A6 | ENC 3, apertar | cria uma marcação no quadro atual (F_<quadro>); nada se já houver uma ali | `marker_add()` |
| A7 | BTN 1 | Insert Keyframe | `anim.keyframe_insert` |
| A8 | BTN 2 | agulha para a chave anterior; nada se não houver | `keyframe_step(next=False)` |
| A9 | BTN 3 | agulha para a próxima chave; nada se não houver | `keyframe_step(next=True)` |
| A10 | BTN 4 | X-Ray liga / desliga | `view3d.toggle_xray` |
| A11 | BTN 5 | shading: Wireframe → Solid → Material Preview → Rendered → Wireframe | `shading_cycle()` |

Chaves de A4: as selecionadas no Graph Editor / Dope Sheet se um estiver
aberto, senão as do quadro atual. A4, A7, A8 e A9 agem nos objetos fixados no
Arduino (P3), se houver; senão, na seleção.

## Painel e telas (vários controladores, 0.1.62)

Adicionado em 2026-11-29 (multi-device, tarefas 2, 6, 10 e 13).

| # | Onde | O que faz |
|---|---|---|
| P1 | Painel: **Connect all** / **Disconnect all** | conecta todos os controladores ligados no USB (4-Mix e Arduino) ao mesmo tempo, ou desconecta todos |
| P2 | Caixa de cada controlador: **Connect** / ✕ | conecta ou desconecta só aquele; os outros continuam funcionando |
| P3 | Caixa: botão do alfinete (**Pin selection**) | fixa os objetos selecionados naquele controlador: ele passa a agir neles, qualquer que seja a seleção (ex.: o Arduino põe chave no personagem enquanto você seleciona outra coisa); a seleção e o modo não mudam. Mostra "acts on: …"; o ✕ ao lado solta e ele volta a seguir a seleção. Fica salvo no .blend; objeto apagado aparece como aviso |
| P4 | Painel: **Overlay in the 3D View** | liga/desliga as linhas de status no canto inferior direito da 3D View, uma por controlador (modo, decks, snap, grade, passo; no Arduino: quadro, play, shading, interpolação, raio-x; e "acts on" quando há objetos fixados). Desde 0.1.77 a do 4-Mix mostra também a mesa de corte: **no ar**, **em preparo**, **plano** (3 / 12), **trecho** (80–169) e **loop** |
| P4b | Painel: **Cut monitor** | abre/fecha o **monitor de corte** (0.1.74): uma janela com duas vistas de câmera lado a lado — à esquerda a câmera **no ar** (borda vermelha), à direita a câmera **em preparo** do SMC-PAD (borda verde) — com o quadro da câmera, linhas de terços e uma barra com câmera, lente, f-stop e foco; embaixo, uma faixa com os planos (o do ar com borda vermelha, o loop em laranja) e a agulha. Só mostra; segue qualquer mudança. A posição é lembrada e ela não fica por cima dos outros programas |
| P5 | Caixa: botão de janela | abre/fecha a janela flutuante daquele controlador, desenhada como o aparelho: cada controle com o que faz agora (segue modo, menus e troca de deck), o rótulo com SHIFT em dourado, e a luz — laranja = aceso, borda laranja piscando = piscando, cinza = com função, apagado = livre. Fica por cima dos outros programas; a posição é lembrada. Fecha sozinha ao desconectar. Desde 0.1.75–0.1.76 também o **SMC-PAD** (pads na cor real, com o objeto guardado) e o **SMC-Mixer** (os 8 canais como no aparelho: knob, as 4 teclas e o fader de cada um, e a fileira de baixo; tudo livre até o mapeamento do personagem). Desde 0.1.77 o cabeçalho quebra em várias linhas quando o status é longo, sempre termina em "acts on: …" (os objetos fixados, ou "selection"), e o 4-Mix mostra o CROSSFADER na seção do mixer |
