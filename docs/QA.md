# Validação local da versão 1.0

Ambiente Windows 11 x64, build 26300, Python 3.12.16, PySide6 Essentials 6.12.1, FFmpeg 9.1. Rodada realizada em 24/12/2026 conforme relógio local.

## Resultados

* scripts/test.ps1 passou no Ruff (lint e formatação), mypy (12 módulos) e pytest (38 testes). O teste de fluxo também passou separadamente com QT_SCALE_FACTOR em 1.25, 1.5 e 2 além de 1. São fatores no processo Qt. Não houve alteração do DPI do Windows nem ensaio em outros monitores.
* As fixtures locais usam padrão de vídeo de teste e amostras silenciosas, sem música ou mídia externa. O ffprobe independente conferiu contêiner, codec, quantidade de faixas, duração de quatro segundos com tolerância de 0,2 s e dimensões de 640 × 360. Foram exportados MP4, MKV, WebM, MP3, WAV, FLAC e M4A. O teste de 720p manteve as dimensões de origem. A cópia de codecs foi exercitada nas colisões de MP4.
* Importação única, múltipla, pasta com CSV ordenado, duplicatas, referências válidas e recusadas, destino com Unicode, nomes reservados, travessia, três políticas de colisão e proteção do original passaram. Arquivo corrompido foi rejeitado. Falta de ferramenta foi testada apontando para diretório sem executáveis. Acesso negado e espaço insuficiente foram simulados.
* A interface processou um lote com sucesso e falha simultâneos, repetição em MP4, cancelamento de WebM ativo e pendente, fechamento em conversão, histórico e reinício. Estado interrompido foi injetado no banco de teste. O teste adicional de teclado exercitou seleção, navegação com Tab, escolha de formato e qualidade e exportação de MP3. As entradas de texto foram inseridas diretamente nos campos pelo teste.
* As capturas reais da janela estão em build/screens após a suíte. Os arquivos vazio.png, selecionado.png, processando.png, erro.png e concluido.png cobrem os dois temas. A falha intencional é a extração de MP3 de um vídeo sem áudio. Os arquivos compacto-* mostram a janela em 800 × 600 lógicos.
* scripts/build.ps1 gerou onedir, instalador por usuário e ZIP portátil. scripts/smoke.ps1 extraiu o ZIP e executou tanto o programa de dist como a cópia extraída a partir de uma pasta de teste, com PATH restrito às pastas de sistema. Ambos os processos concluíram com código 0. O diagnóstico abriu a janela e passou pelo fluxo real de importação, fila, exportação MP4 e verificação por ffprobe. Os resultados temporários foram descartados.
* O instalador foi compilado, sem instalação ou desinstalação do produto. Não houve validação em máquina limpa, Windows 10, hardware de áudio, arquivos extensos, ou conta autenticada. Arrastar pelo Explorer e diálogos nativos não foram automatizados. Artefatos sem assinatura. Hashes locais em release/SHA256SUMS.txt.

## Reprodução

Use os comandos do README. Build, release, mídias, banco e capturas são gerados localmente e ficam fora do Git. A execução de smoke mantém uma cópia independente do pacote extraído em build para inspeção.

## Links e limites da validação

* A captura referencia.png mostra a fila com um link salvo que voltou selecionável após reiniciar. test_saved_link_to_export verifica que o botão Baixar e exportar já fica disponível imediatamente ao carregar o link. O botão de associação foi removido.
* test_playlist_download simula os metadados e a rede para dois itens de uma playlist. A combinação de vídeo e áudio silencioso separados é real, com validação das duas saídas em H.264 e AAC. A suíte também verifica URLs inválidas, domínios, IP privado, DRM, liberação de conteúdo musical e cancelamento antes da consulta.
* Fora da suíte, com o código-fonte, foi realizada uma transferência de vídeo sem áudio do YouTube com identificação Creative Commons na fonte (aqz-KE-bpKQ). Para esse teste o seletor foi limitado a vídeo sem áudio de até 240p. A transferência de 7.502.521 bytes e o MP4 exportado foram examinados com ffprobe. A saída em AV1 tinha 634,57 s. Não houve transferência da trilha sonora, e as cópias temporárias foram descartadas.
* Uma playlist pública do YouTube retornou 19 itens. Os testes de Instagram e TikTok consultaram apenas metadados, com sucesso para um Reel e um TikTok. Um segundo post do TikTok foi bloqueado pela plataforma. Os exemplos de consulta vieram dos [testes de Instagram](https://github.com/yt-dlp/yt-dlp/blob/2026.12.12/yt_dlp/extractor/instagram.py) e [testes de TikTok](https://github.com/yt-dlp/yt-dlp/blob/2026.12.12/yt_dlp/extractor/tiktok.py) do yt-dlp. Não foi validado um download completo nesses dois serviços nem no SoundCloud. Não foi executada uma transferência de áudio externo.
