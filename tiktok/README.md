# Contenido TikTok @sae.41

Nicho: frases y consejos sobre todas las emociones (amor, desamor, odio, alegría, agradecimiento, etc.).

- `generador/gen.py`: crea los videos (10 s, 1080x1920, gancho arriba, frase con fondo no sólido, música original épica: cuerdas + silencio + boom grave, ver generador/musica.py).
  Uso: `python3 generador/gen.py lotes/lote-NN.json videos`
- `lotes/`: cada lote son 10 publicaciones (2 al día, 12:30 p. m. y 8:30 p. m., hora de Nueva York).
- `videos/`: los MP4 que Buffer descarga desde
  `https://raw.githubusercontent.com/aramyalberto575-cpu/Mi-primer-proyecto/main/tiktok/videos/<id>.mp4`

Reglas de estilo: frases 100 % originales y nunca repetidas (revisar todos los lotes anteriores),
un gancho corto en la caja blanca (usar `|` para el salto de línea), caption con gancho + pregunta o llamada a guardar,
8 hashtags (#frases, 5 del tema, #parati, #fyp), sin menciones.
Moods: calido, esperanza (positivos, música mayor); rosa, noche, aurora (emotivos, música menor).
Mediodía = emociones ligeras/positivas; noche = emociones intensas.

## Carruseles (Metricool)
- `generador/carrusel.py`: 3 imágenes por publicación (gancho grande + "Desliza >>", frase, CONSEJO + "Guárdalo para cuando lo necesites").
  Uso: `python3 generador/carrusel.py lotes/carruseles-NN.json imagenes`
- Se programan en Metricool con `autoAddMusic: true` (TikTok pone un audio en tendencia), uno cada 2 días a las 18:00.
- Metricool gratis: máximo 20 publicaciones publicadas por mes; usar como mucho 15 carruseles al mes.
