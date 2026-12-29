# Componentes da versão pessoal 1.0

O símbolo e o ícone pertencem à CodeFable. Os arquivos originais vieram de CodeFable/public/brand e foram usados a pedido do titular do projeto. Os demais pictogramas foram desenhados para este aplicativo. Segoe UI é carregada do Windows.

* Python 3.12.16, licença PSF em Python.txt. Fonte em https://www.python.org/downloads/source/
* Qt, PySide6 Essentials e Shiboken 6.12.1 sob LGPLv3. Bibliotecas dinâmicas substituíveis em _internal. Consulte LGPL-3.0.txt e GPL-3.0.txt. É permitida engenharia reversa para depurar modificações dessas bibliotecas. Fontes em https://download.qt.io/official_releases/qt/6.12/6.12.1/ e https://code.qt.io/cgit/pyside/pyside-setup.git/tree/?h=v6.12.1
* FFmpeg e ffprobe são programas independentes da compilação Essentials 9.1 da Gyan, GPLv3, sem modificações. Consulte GPL-3.0.txt e FFmpeg.txt. Binários em https://github.com/GyanD/codexffmpeg/releases/tag/9.1 e fontes FFmpeg em https://github.com/FFmpeg/FFmpeg/tree/74e4393595. Bibliotecas e opções em https://www.gyan.dev/ffmpeg/builds/ e no comando ffmpeg -buildconf.
* Bootloader PyInstaller 6.22.3 sob GPL com exceção para empacotamento, https://pyinstaller.org/en/stable/license.html

Pacote para uso pessoal local. Antes de redistribuir binários a terceiros, providencie o código-fonte correspondente completo, incluindo bibliotecas, patches e instruções da compilação usada. Esse conjunto de fontes externas não acompanha o pacote pessoal.

* yt-dlp 2026.12.12 para Windows, https://github.com/yt-dlp/yt-dlp/releases/tag/2026.12.12. Consulte YTDLP-LICENSE.txt. O código principal é Unlicense e o executável empacotado contém dependências sob outras licenças, incluindo GPLv3.
* Deno 2.9.10, MIT, https://github.com/denoland/deno/releases/tag/v2.9.10. Consulte DENO-LICENSE.txt.


## Distribuição online (GitHub Releases)

Os pacotes com `Online` no nome contêm os arquivos do aplicativo e scripts de configuração, sem redistribuir os binários de terceiros acima. A configuração baixa uv 0.14.0 da distribuição oficial da Astral (https://github.com/astral-sh/uv/releases/tag/0.14.0), o Python gerenciado pelo uv, as rodas de PySide6 Essentials e Shiboken do PyPI, FFmpeg/ffprobe da Gyan, yt-dlp e Deno dos releases upstream fixados nos scripts. Os arquivos de terceiros baixados permanecem na pasta local da instalação. Os termos e licenças de cada fornecedor continuam aplicáveis. O usuário pode inspecionar os scripts e os códigos-fontes upstream, e não há proibição de substituir bibliotecas nos termos das respectivas licenças. O pacote offline pessoal mantém a restrição de redistribuição descrita acima.
