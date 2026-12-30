# One Heartbeat interativo

Versão navegável do filme [One Heartbeat](https://github.com/igorfcfs/one-heartbeat). O coração é calculado na placa de vídeo, em tempo real, com a geometria, o movimento, os materiais e as luzes do original.

## Abrir

```
python serve.py
```

Abre em `http://localhost:8043`. Precisa de um navegador com WebGL 2 e aceleração gráfica.

## Como a qualidade é preservada

- **Malhas:** todos os vértices e triângulos do original, sem redução.
- **Valvas:** as posições simuladas dos 240 quadros do ciclo. A mitral é guardada em 16 bits; as demais malhas, em 32.
- **Renderizador:** `web/js/engine.js` repete as fórmulas de `rend.c` e o acabamento de `eng.py`.
- **Movimento:** o número de amostras por quadro se adapta à máquina. Ao pausar, a imagem acumula 96 amostras (o filme usa de 7 a 12). "Qualidade máxima" usa sempre as amostras do filme.

Diferença para o renderizador original, mesmos quadros em 1920 x 1080, sem texto nem granulação:

| Cena | Tempo | PSNR | Diferença média (de 255) |
|---|---|---|---|
| Coração | 5,5 s | 67,7 dB | 0,01 |
| Interior | 8,0 s | 64,6 dB | 0,01 |
| Capilar | 6,0 s | 61,2 dB | 0,02 |
| Valva aórtica | 7,5 s | 61,4 dB | 0,03 |
| Valva mitral | 1,0 s | 59,2 dB | 0,04 |

## Refazer os dados

1. Compile e rode `src/build.sh` do projeto original em uma cópia. No Windows, compile `mitral_sim.c` com `-include tools/glibc_rand.h`: o traçado das cordas usa `rand()`, e a sequência do Windows é outra.
2. `python tools/export.py <cópia>/src web/data`
3. Para comparar, gere os quadros com `tools/reference.py` e abra `web/compare.html`.

Licença MIT, a mesma do original. Fontes Inter e Cormorant Garamond sob SIL Open Font License.
