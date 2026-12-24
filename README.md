# CodeFable Export

Suas mídias, do seu jeito.

Aplicativo local em português para Windows 10/11 x64. A versão 1.0 é pessoal e não tem assinatura digital. O instalador por usuário cria um atalho no menu Iniciar. Na versão portátil, extraia a pasta inteira antes de abrir CodeFable-Export.exe. Mantenha bin e _internal ao lado dele. Python, Qt, FFmpeg, ffprobe, yt-dlp e Deno já acompanham a distribuição.

## Baixar por link

1. Cole um link ou uma lista com um endereço por linha e clique em Adicionar. Os vídeos ficam selecionados. Para uma playlist do YouTube, clique em Listar vídeos e escolha as faixas desejadas.
2. Selecione formato, qualidade e pasta de destino.
3. Clique em **Baixar e exportar**. O aplicativo consulta a plataforma, transfere a mídia para uma pasta temporária, converte e valida o resultado. O Windows abre o arquivo pelo menu da linha ou o destino pelo botão Abrir pasta. A pasta padrão fica em Vídeos/CodeFable.
4. Em caso de falha, use Ver falha e o menu de ações para tentar novamente. Uma falha não interrompe os outros itens.

| Fonte | Links aceitos |
| --- | --- |
| YouTube | Vídeo, youtu.be, Shorts e playlist pública de até 500 itens. Um link watch com v e list adiciona só o vídeo. Para listar todos use o endereço da playlist. |
| Instagram | Reel ou publicação pública com um único vídeo. |
| TikTok | Vídeo público no perfil ou link curto vm, vt e /t/. |
| SoundCloud | Endereço de uma faixa individual com áudio HTTPS disponível. Escolha um formato de áudio. |

A disponibilidade depende da plataforma, do acesso público e dos formatos HTTPS oferecidos. Não há login, importação de cookies ou suporte a DRM, transmissões ao vivo, conteúdo privado ou mídia acima de 16 GiB por item. O aplicativo não garante que todo link seja compatível.

## Converter arquivos locais

Arraste uma pasta ou arquivos, use Arquivos ou cole caminhos absolutos locais. Marque os itens e use Exportar selecionados. Esta função opera offline com mídias próprias ou disponíveis na sua biblioteca autorizada. Não é preciso colar links. Para exportações do Takeout, extraia o ZIP primeiro. O CSV UTF-8 separado por vírgulas aceita Video ID, ID do vídeo ou video_id e título opcional Title ou title. Limites de 2 MB e 10 mil entradas por CSV. Caminhos listados no CSV são ignorados.

Em Configurações, ajuste tema, concorrência (1 a 4), cópias, numeração na ordem da fila, subpastas por formato e colisões. O padrão renomeia com sufixo. Substituir pede confirmação para o lote. Pular descarta a conversão se o nome final já existir. Limpar remove a fila e mantém o histórico e os arquivos.

## Formatos

MP4 e MKV usam H.264/AAC. WebM usa VP9/Opus. Original, 1080p, 720p e 480p limitam a altura sem ampliação. A opção de preservar codecs tenta cópia direta para Original em combinações compatíveis. Se o contêiner recusar, desative a opção e tente novamente. Reencodar não recupera detalhes. Só o primeiro vídeo e o primeiro áudio são selecionados. Legendas, capas, capítulos e faixas adicionais não têm preservação garantida.

MP3 e M4A (AAC) aceitam 128, 192, 256 e 320 kbps, com 192 por padrão. WAV usa PCM de 24 bits e FLAC usa compressão sem perdas. Uma entrada sem áudio não pode ser exportada como áudio.

## Teclado e dados

Ctrl+O abre arquivos, Ctrl+Shift+O abre uma pasta, Ctrl+L foca a entrada, Ctrl+Enter adiciona, Ctrl+E exporta, Esc cancela e Ctrl+H mostra o histórico. Use Tab para navegar, Espaço na primeira coluna para marcar e Enter na tabela para ações. Em janelas compactas role até as opções.

Dados em %LOCALAPPDATA%\CodeFable Export. A fila não retoma sozinha. O histórico exibe as 500 últimas operações. A desinstalação preserva dados e exportações.

## Recompilar no Windows

Na raiz, com Python Launcher, pip, PowerShell 7, curl, tar e winget disponíveis, execute em sequência:

    ./scripts/bootstrap.ps1
    ./scripts/test.ps1
    ./scripts/build.ps1
    ./scripts/smoke.ps1

O bootstrap instala uv localmente, Python 3.12.16 gerenciado pelo uv e Inno Setup 6.7.3 para o usuário quando necessário. O build recria dist/CodeFable-Export e grava o instalador, o ZIP e SHA256SUMS.txt em release. Para executar a partir do código, use .venv/Scripts/python src/main.py. Verifique o hash do pacote antes de abrir. Consulte docs no repositório e licenses na distribuição.
