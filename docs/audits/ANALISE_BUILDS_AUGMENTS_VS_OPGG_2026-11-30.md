# Builds e augments: nós vs OP.GG (30/11/2026)

Só análise. Nenhum dado do OP.GG foi copiado para o repo nem usado para afinar pesos.
O OP.GG (ARAM Mayhem, patch 16.23) foi lido no browser para 50 campeões e comparado com
a nossa tier list exportada a 25/11 (`tierlist.json`, build_version 3, run 6). Os números
de vitória abaixo são nossos: AramHex 16.23, servidores CN, ~5M jogos
(github.com/czgreat/aramhex-data, CC BY-NC 4.0).

Campeões: Aatrox, Ahri, Akali, Ashe, Brand, Caitlyn, Cho'Gath, Darius, Draven, Dr. Mundo,
Ezreal, Fiora, Garen, Gwen, Irelia, Jax, Jayce, Jhin, Jinx, Kai'Sa, Karthus, Kassadin,
Katarina, Kayle, Kha'Zix, Lee Sin, Lux, Malphite, Master Yi, Miss Fortune, Mordekaiser,
Nasus, Nautilus, Ryze, Samira, Senna, Seraphine, Sett, Sona, Swain, Sylas, Vayne, Veigar,
Viego, Vladimir, Xerath, Yasuo, Zac, Ziggs, Zyra.

## Resumo

- **Builds: o OP.GG está mais certo do que nós.** [Provável, forte] Medimos itens pela
  vitória, e nos itens a vitória está enviesada pelo estado do jogo: itens de luxo
  compram-se a ganhar, itens defensivos compram-se a perder. As nossas builds acertam
  os 3 primeiros itens e falham os slots 4 a 6.
- **Augments: a nossa mede melhor a força.** [Certo, teste fora da amostra de 24/11]
  Mas tem dois defeitos que estragam o topo da lista: augments com 1 jogo no campeão
  e augments de quest (DOOM, Hand of Baron).
- A popularidade foi rejeitada nos augments com razão. Nos itens, a mesma lógica não
  se aplica: aí a escolha dos jogadores é melhor sinal do que a vitória.

## 1. Builds

### O que medi
| Medida | Resultado |
|---|---|
| Itens em comum (top 6 do OP.GG vs a nossa build de 6) | 148 de 300 (49%) [Certo] |
| Botas iguais | 40 de 50 [Certo] |
| Slots 1 a 3: % dos jogos do campeão que acabam com esse item (mediana) | 57% [Certo] |
| Slots 4 a 6 (nossos), mesma medida | 9% [Certo] |
| Slots 4 a 6 do OP.GG, medidos nos mesmos dados CN | 26% [Certo] |
| Slots 4 a 6 nossos com menos de 10% dos jogos | 76 de 150 [Certo] |
| Família Tear (Muramana, Seraph's, Archangel's, Rod of Ages, etc.) no top 8 do OP.GG / na nossa build | 12 / 5 campeões [Certo] |

### Porque falham (por ordem de impacto)

**B1. A vitória dos itens mede o estado do jogo, não o item.** [Provável, forte]
- Endless Hunger ganha em 92% dos campeões (+3,5 pp de mediana) e está em 15 das 50
  builds. Thornmail perde em 95% dos campeões (−3,8 pp), Randuin's em 95% (−3,4 pp). [Certo]
- Nenhum item é bom ou mau em quase todos os campeões. A explicação é a ordem de compra:
  o 5.º e 6.º item só existem em jogos longos ou ganhos; Thornmail e Randuin's compram-se
  quando o AD inimigo já está alimentado. [Provável]
- Os slots 4 a 6 vêm da tier list de itens (50% vitória). Por isso saem itens raros com
  vitória alta: Warmog's na Akali, Ardent Censer e Jak'Sho na Senna, Death's Dance na
  Katarina, Endless Hunger em quase todos os AD. [Certo]
- No OP.GG estes slots são o que os jogadores compram a seguir. Aqui isso é mais fiável. [Provável]

**B2. O core escolhido é o que mais ganha, não o que mais se joga.** [Certo, código]
- `reference_build` escolhe o core com mais vitórias entre os que têm ≥5% de pick.
  Em 13 dos 50 nenhum core chega a 5% (builds espalhadas) e o código cai para "qualquer
  core com ≥5000 jogos": ganha um estilo minoritário. Em 14 dos 50 o nosso core não é o
  mais jogado. [Certo]
- Malphite: recomendamos tanque; nos próprios dados CN 67% dos jogos acabam com
  Malignance (AP). O AP está espalhado por muitos cores pequenos, por isso nenhum chega
  ao topo. [Certo]

**B3. A build não troca de tanque para AP/AD quando compras outra coisa.** [Certo, código]
- `follow_owned` só troca entre "ad" e "ap". Itens de tanque não têm arquétipo, por isso
  um plano tanque nunca muda. Malphite AP, Sylas, Mordekaiser, Swain e Darius ficam presos. [Certo]

**B4. Tear/mana: o dado de origem não tem os itens transformados.** [Certo] / causa do bug [Provável]
- A tabela de itens finais do AramHex não tem Seraph's, Muramana nem Fimbulwinter
  (0 linhas). Manamune e Archangel's só contam quando nunca transformaram, ou seja,
  jogos curtos ou perdidos: −3 a −15 pp, posição 15 a 84 na lista. [Certo]
- O core ainda os põe no slot 2 (Ezreal, Jayce, Kassadin, Ryze, Veigar), mas a adaptação
  só protege o slot 1 e a força desse item pelo rank é quase zero. Qualquer troca com
  motivo tira-o, e sem item Tear no plano o "Tear cedo" nunca dispara. É a causa provável
  de os itens de Tear nunca aparecerem. [Provável]

**B5. Região.** [Certo nos dados]
- Na China, Miss Fortune AP (75% dos jogos) e Darius tanque são o normal. Não é erro de
  dados, mas no EUW fica estranho. Resolve-se com B2 e B3 (seguir o que compras).

### Qual mede melhor nos itens
O OP.GG. [Provável] Os augments vêm em cartas aleatórias, por isso comparar a vitória
entre eles é quase justo. Os itens estão sempre disponíveis e compram-se conforme o jogo
corre, por isso a vitória mistura o item com a situação. A escolha de quem joga muito é,
aqui, melhor sinal. A vitória dos itens só serve para desempatar itens com quota parecida.

## 2. Augments (50 campeões)

### O que medi
| Medida | Resultado |
|---|---|
| Posição mediana, na nossa lista de 237, dos top 10 do OP.GG | #34 [Certo] |
| Top 5 do OP.GG (250): ganham >0,5 pp / empatam / perdem >0,5 pp | 128 / 50 / 72 [Certo nos dados CN] |
| O nosso top 5 que está no top 20 do OP.GG | 75 de 250 [Certo] |
| Campeões com uma quest (DOOM, Hand of Baron) no nosso top 5 | 28 de 50 [Certo] |
| Campeões com um augment de <100 jogos no nosso top 5 (fora quests) | 5 de 50 [Certo] |

### Onde estamos errados (bugs nossos)
**A1. Augments com 1 jogo no campeão sobem ao topo.** [Certo]
Enchanting Butterflies no Karthus (#1), Windspeaker's Blessing no Lee Sin (#3), Spirit Bomb
no Swain (#4): 1 jogo cada; Windspeaker's no Vladimir (#2) também quase sem jogos. Herdam o nível "role" (média
da classe) e ficam com tier S. São augments que esse campeão quase nunca recebe. Em
toda a lista (173 campeões), 65 entradas de top 10 têm <100 jogos.

**A2. As quests estão sobrevalorizadas.** [Provável]
DOOM e Hand of Baron aparecem no top 5 de 28 dos 50 campeões com 0,1k a 3k jogos.
A AramHex conta o augment "na posse no fim do jogo": uma quest só conta se o jogo durar
até ela render, e a própria AramHex exclui outra quest por este viés. O efeito medido
(+5 a +13 pp) é em grande parte o jogo ter corrido bem.

### Onde o OP.GG tem razão
- Augments positivos mas modestos que pomos baixo porque 40 outros medem mais: Spin To
  Win no Garen (+0,8 pp, nossa #43), Ultimate Revolution no Malphite (+0,5 pp, #45). [Provável]
  Com A1 e A2 corrigidos sobem só 1 a 3 lugares: o resto é mesmo haver augments que medem mais. [Provável]
- Nos tanques (Sett, Zac) os 3 primeiros coincidem quase todos (Goliath, Steel Your Heart,
  Circle of Death, Tank Engine). [Certo]

### Onde a nossa tem razão
- Muito escolhidos e perdem, em amostras grandes [Certo nos dados CN]: Skilled Sniper
  (Jayce −2,4 pp em 106k jogos; Lux −2,1), Jeweled Bracelet no Ezreal (−2,5, 111k),
  Arcane Axiom no Karthus (−1,4, 132k), Upgrade Infinity Edge na Senna (−3,7) e no Garen
  (−1,7), RISE no Garen (−4,7), Chain Reaction no Lee Sin (−3,8), Nightstalking no
  Kha'Zix (−2,8).
- Fortes e pouco escolhidos: The Boom and the Bass, Mystic Punch, Ultra Hydra e Take'em
  Down nos lutadores; Draw Your Sword na Samira (+16,8 pp, 37k); Armored Impact no Malphite
  (+11,8 pp). [Certo nos dados CN]
- Porquê: as cartas são aleatórias, por isso a vitória compara opções que calharam a
  quem calhou. O OP.GG mostra preferência; a preferência segue o nome e a facilidade de
  uso (upgrades de itens, alcance, escudos). [Certo: 0,915 vs 0,39 no teste 16.22→16.23]

### Haste (Recursion, Ultimate Recursion, Arcane Axiom)
O OP.GG põe haste no topo da maioria dos magos; os nossos dados dão −1 a −2 pp.
Continua por resolver: vitória pode enganar (Decidido 24/11), e só dano/min por augment
(MayhemStats) separa as duas leituras. Até lá, nada muda. [Suposição] que o haste aumenta
a prestação.

## 3. Alterações propostas (Proposta, por aprovar)

Ordem por impacto/esforço. Nada implementado.

1. **A1, pool real do campeão.** Augment com menos de 100 jogos no campeão (ou <0,1% dos
   jogos dele) nos dois patches = fora do pool, tier E, nunca nível "role". Pequeno.
2. **B2+B5, core pelo estilo mais jogado.** Primeiro o arquétipo dominante pela quota dos
   itens finais (AP / AD / tanque / suporte), depois o core mais jogado dentro dele. A
   vitória só desempata cores com quota parecida (±20%).
3. **B1, slots 4 a 6 por quota de compra.** Itens com ≥10% dos jogos no campeão, dentro
   do arquétipo, ordenados pela quota; vitória com peso ≤20% e só como desempate. Itens
   reativos (Thornmail, Randuin's, Kaenic, QSS, Mercurial, anti-cura) nunca pela vitória:
   só pelas regras situacionais.
4. **B3, seguir compras de tanque.** `follow_owned` passa a ter o arquétipo "tank": um
   plano tanque troca para AP/AD (e o contrário) quando ≥1000 de ouro em itens o mostram.
5. **B4, Tear.** Medir Manamune/Archangel's/Winter's pelo core (onde aparecem bem) e não
   pela lista de itens finais; o item Tear do core fica protegido na adaptação, como o
   slot 1. Liga com o bug "Tear nunca aparece".
6. **A2, quests com teto A** e marca de amostra curta, até haver efeito por ronda de
   escolha (teste do 16.24 já decidido).
7. **Validação antes de ligar 2 e 3:** comparar, nos teus jogos guardados e num patch
   seguinte, build por quota vs build atual. Aviso: um viés que se repete entre patches
   (B1) também passa num holdout por patch, por isso esse teste sozinho não chega. [Provável]
