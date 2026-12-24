# Arquitetura

O processo principal usa Python 3.12.16, PySide6 Essentials 6.12.1 e SQLite. O ponto de entrada src/main.py configura traduções, bloqueio por biblioteca, log rotativo e a janela. O aplicativo usa a área local de dados definida pelo Qt e não requer servidor próprio.

* core/model.py define Item, State e Options. Cada linha tem um identificador interno separado da origem. Vídeos remotos entram na mesma fila que os arquivos locais.
* services/downloads.py consulta metadados com yt-dlp e Deno, valida origens e transfere a mídia em trechos de até 8 MiB solicitados por HTTP Range. Faixas separadas são processadas como duas entradas locais pelo FFmpeg. O progresso do item indica a etapa corrente e o agregado reserva metade para cada etapa.
* services/library.py interpreta URLs, percorre pastas, importa CSV e reconcilia IDs. Store persiste fila e preferências como JSON em prefs e resultados em history. A primeira versão usa user_version 1. Ao restaurar, trabalhos ativos e pendentes tornam-se cancelados e desmarcados.
* services/media.py usa ffprobe para identificar faixas e duração, prepara os argumentos do FFmpeg e valida o temporário. A publicação no mesmo volume é serializada. No Windows, rename falha se o nome já existir. replace só é solicitado no modo de substituição confirmado.
* ui/window.py controla seleção e despacho de até quatro trabalhos. ui/tasks.py isola a leitura e conversão em QRunnable. Somente a thread da janela grava a biblioteca. A duração vem do contêiner e o progresso vem de out_time_us. A barra geral atribui o mesmo peso a cada item e conta falhas e cancelamentos como itens encerrados. Sem duração a barra fica indeterminada.
* ui/theme.py centraliza a paleta e os pictogramas. O painel de saída passa para baixo da fila com largura inferior a 1020 pixels lógicos.

O empacotamento onedir mantém Qt dinâmico e as ferramentas multimídia em bin. O modo de diagnóstico --verify abre uma janela com banco temporário, importa a mídia indicada, converte para MP4, valida e descarta a pasta de teste. Ele não altera a biblioteca cotidiana.
