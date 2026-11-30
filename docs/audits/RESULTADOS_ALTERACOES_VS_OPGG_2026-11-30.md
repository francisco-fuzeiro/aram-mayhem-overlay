# Depois das alterações 1–6: nova comparação com o OP.GG e teste 7 (30/11/2026)

Só análise. Nenhum dado do OP.GG foi copiado para o repo nem usado para afinar pesos.
Tier list reconstruída com o código de 5bb4ab2 (BUILD_VERSION 5), mesmos dados
AramHex 16.23 (CN) e os mesmos 50 campeões da análise anterior
(`ANALISE_BUILDS_AUGMENTS_VS_OPGG_2026-11-30.md`).

## Resumo
- **Builds melhoraram muito e já seguem o que se compra.** [Certo] Itens em comum com o
  OP.GG 49% → 66%; slots 4–6 deixaram de ser itens raros (quota mediana 9% → 29%).
- **Teste 7 (jogadores reais EUW) confirma, fora do OP.GG.** [Certo] Coincidência com os
  itens que os jogadores acabaram 0,51 → 0,64; a build nova é igual ou melhor em 232 de 263.
- **Augments: o topo ficou limpo, a ordem geral mudou pouco.** [Certo] Quests no top 5:
  115 de 173 campeões → 0. A posição dos favoritos do OP.GG quase não mexe (#34 → #32),
  o que confirma a conclusão anterior: a diferença restante é popularidade vs força. [Provável]

## Builds (50 campeões)
| Medida | Antes | Depois | OP.GG |
|---|---|---|---|
| Itens em comum (top 6 OP.GG vs nossa build) | 148/300 | 198/300 | — |
| Posição mediana, na nossa lista, dos 6 do OP.GG | 8 | 4 | — |
| Slots 4–6: quota mediana nos dados CN | 9% | 29% | 26% |
| Slots 4–6 com <10% dos jogos | 76/150 | 11/150 | — |
| Campeões com item da família Tear na build | 5 | 7 | 12 |

- Estilos: Malphite passa a AP por defeito, com variante tanque; Darius tanque por
  defeito, com variante AD; MF só AP (92% dos jogos CN). [Certo]
- Adaptação (pedido 30/11): augment com item nomeado (ex. quest do Heartsteal) escolhe
  o estilo antes das compras; depois mandam as compras (≥1000 de ouro, 1,5× o 2.º); só
  depois o estilo mais jogado. [Certo, testes]
- Tear ainda abaixo do OP.GG (7 vs 12). [Provável] Parte é região (CN joga menos Tear),
  parte é o dado de origem não ter Seraph's/Muramana.

## Teste 7: builds vs o que os jogadores acabaram (263 jogadores EUW, 27 jogos guardados)
| Medida | Antiga | Nova |
|---|---|---|
| Coincidência média com os itens acabados | 0,506 | 0,643 |
| Jogadores: nova ≥ antiga / nova > antiga / antiga > nova | — | 232 / 143 / 31 |
| Estilo certo: só por defeito / com augments | — | 229 / 231 de 263 |

Limite: o mesmo viés entre patches passaria também aqui; mas estes jogos são EUW e não
CN, por isso medem uma coisa diferente da que afinou os dados. [Provável]

## Augments (50 campeões)
| Medida | Antes | Depois |
|---|---|---|
| Posição mediana dos top 10 do OP.GG na nossa lista | #34 | #32 |
| O nosso top 5 dentro do top 20 do OP.GG | 75/250 | 84/250 |
| Campeões (todos, 173) com quest no top 5 | 115 | 0 |
| Augments com <100 jogos no campeão no top 5 | 5/50 | 0 |

## Conclusões
1. Nos itens, seguir a quota de compra estava certo: subiu nas duas medidas
   independentes (OP.GG e jogos EUW). [Certo]
2. Nos augments, a lista continua a discordar do OP.GG onde o OP.GG mede popularidade
   (Skilled Sniper, Jeweled Bracelet, haste). Não mudar a ponderação por isto. [Provável]
3. Por resolver: haste (só com dano/min do MayhemStats), quests (efeito por ronda no
   16.24), Tear na região EUW. [Certo, já decidido]
4. Não testado em jogo. [Certo]
