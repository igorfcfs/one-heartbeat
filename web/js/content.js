// Interface text. Captions follow the film; part descriptions are basic anatomy.
export const NAMES = { ext: 'Coração', cap: 'Capilar', mit: 'Valva mitral', ao: 'Valva aórtica', cut: 'Interior' };
export const INTRO = {
  ext: ['O coração', 'Nada aqui foi filmado. Cada quadro é calculado.', 'Arraste para girar. Clique em um nome para saber mais.'],
  cut: ['Quatro câmaras', 'O mesmo coração, aberto no plano das quatro câmaras.', 'Entre nas valvas clicando nos nomes.'],
  mit: ['Valva mitral', 'Não é animada. É resolvida como uma membrana sob a pressão do sangue.', 'Você está dentro do ventrículo esquerdo, olhando para cima.'],
  ao: ['Valva aórtica', 'Três válvulas em um anel de 23 mm.', 'Você está dentro da aorta, olhando para o ventrículo.'],
  cap: ['Capilar do pulmão', 'Mais estreito que as células dentro dele. Elas se dobram e passam em fila.', 'O sangue escuro clareia ao receber oxigênio.'],
};
export const FILM = {
  ext: [[1, 6.1, 'One Heartbeat', 'Nada aqui foi filmado. Cada quadro é calculado.']],
  cap: [[.5, 3.7, 'Capilar do pulmão', 'Mais estreito que as células dentro dele. Elas se dobram e passam em fila.'], [3.8, 6.9, '0,75 segundo', 'O suficiente para carregar oxigênio. O sangue escuro clareia.']],
  mit: [[.6, 4.2, 'Valva mitral', 'Não é animada. É resolvida como uma membrana sob a pressão do sangue.'], [4.4, 7.4, 'A pressão sobe', 'As cordas esticam. A valva fecha. Tum.'], [7.7, 9.8, 'Enchimento', 'A pressão cai. Ela abre de novo.']],
  ao: [[.5, 2.3, 'Valva aórtica', 'Três válvulas. Um anel de 23 mm.'], [2.5, 5.3, 'Ejeção', 'O ventrículo dispara. O sangue parte para o corpo.'], [5.5, 8.2, 'A pressão inverte', 'Três bordas se encontram. Tá.']],
  cut: [[.6, 10.6, '100 mil vezes por dia', 'Modelado, simulado e renderizado em código.']],
};
export const PARTS = {
  aorta: ['Aorta', 'A maior artéria do corpo. Leva o sangue oxigenado do ventrículo esquerdo para todo o corpo.', 'ao', 'Ver a valva aórtica'],
  pulmonary_trunk: ['Tronco pulmonar', 'Leva o sangue pobre em oxigênio do ventrículo direito para os pulmões.', 'cap', 'Seguir até o capilar do pulmão'],
  svc: ['Veia cava superior', 'Traz de volta ao átrio direito o sangue da cabeça, dos braços e do tórax.'],
  ivc: ['Veia cava inferior', 'Traz de volta ao átrio direito o sangue do abdome e das pernas.'],
  ra: ['Átrio direito', 'Recebe o sangue que volta do corpo e o passa ao ventrículo direito.', 'cut', 'Abrir o coração'],
  rv: ['Ventrículo direito', 'Bombeia o sangue para os pulmões. Sua parede é mais fina que a do ventrículo esquerdo.', 'cut', 'Abrir o coração'],
  lv: ['Ventrículo esquerdo', 'Bombeia o sangue para todo o corpo. É a câmara de parede mais espessa.', 'cut', 'Abrir o coração'],
  la: ['Átrio esquerdo', 'Recebe dos pulmões o sangue oxigenado e o passa ao ventrículo esquerdo.', 'cut', 'Abrir o coração'],
  lad: ['Artéria descendente anterior', 'Ramo da coronária esquerda. Desce pela frente do coração e irriga o músculo.'],
  rca: ['Artéria coronária direita', 'Percorre o sulco entre o átrio e o ventrículo direitos.'],
  circumflex: ['Artéria circunflexa', 'Ramo da coronária esquerda que contorna o lado esquerdo do coração.'],
  pulmonary_veins: ['Veias pulmonares', 'Trazem dos pulmões o sangue oxigenado até o átrio esquerdo.', 'cap', 'Ver o capilar do pulmão'],
  c_ra: ['Átrio direito', 'Recebe o sangue que volta do corpo.'], c_rv: ['Ventrículo direito', 'Bombeia o sangue para os pulmões.'], c_la: ['Átrio esquerdo', 'Recebe dos pulmões o sangue oxigenado.'], c_lv: ['Ventrículo esquerdo', 'Bombeia o sangue para todo o corpo. Compare a espessura da parede com a do lado direito.'],
  c_tri: ['Valva tricúspide', 'Separa o átrio e o ventrículo direitos. Aqui ela é animada, não simulada.'], c_mit: ['Valva mitral', 'Separa o átrio e o ventrículo esquerdos. Aqui dentro ela é uma versão animada. A simulada tem uma cena própria.', 'mit', 'Entrar na valva mitral'],
  m_ant: ['Folheto anterior', 'O maior dos dois folhetos da mitral. Mede 22,2 mm neste modelo.'], m_post: ['Folheto posterior', 'Mais curto e com base mais larga. Mede 14,8 mm neste modelo, acima da faixa publicada de 9,8 ± 2,0 mm.'], m_ch: ['Cordas tendíneas', 'Ligam os folhetos ao músculo. Esticam quando a pressão sobe e impedem que a valva vire para o átrio.'], m_pap: ['Músculo papilar', 'Ancora as cordas na parede do ventrículo.'],
  a_c0: ['Válvula semilunar', 'Uma das três que formam a valva aórtica. As três foram simuladas da mesma forma.'], a_ost: ['Óstio coronário', 'Entrada de uma artéria coronária, que irriga o próprio coração.'],
  p_cell: ['Hemácia', 'Dobra em forma de paraquedas para passar pelo capilar.'], p_wall: ['Parede do capilar', 'Fina o bastante para o oxigênio atravessar.'], p_net: ['Rede de capilares', 'Envolve os alvéolos, onde o ar chega.'],
};
