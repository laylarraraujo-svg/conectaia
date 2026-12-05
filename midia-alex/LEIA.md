# Mídia — Vereador Alex Tailândia

Arquivos para editar os vídeos do Alex (tela cheia, padrão aprovado).

- `assets/trilha_suspense.mp3` — trilha de fundo (suspense) aprovada pela Layla
- `assets/logo_tarja_alex.png` — logo "Tarja Alex" (canto superior esquerdo e cartão final)
- `assets/Anton.ttf` — fonte das frases animadas
- `scripts/editor_tela_cheia.py` — editor: cortes sem silêncio, 1,2x, estilo cinematográfico,
  legenda fina abaixo do queixo, frases animadas, tarja em faixas, borda colorida, música e cartão final
- `scripts/exemplo_cfg_vans.json` — exemplo de configuração (vídeo das vans escolares, 40ª sessão)

Para usar, copie os assets para a pasta indicada em `A` no script e rode
`python3 editor_tela_cheia.py config.json` (precisa de ffmpeg, Pillow, numpy e transcrição em JSON).
