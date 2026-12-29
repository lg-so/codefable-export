# Validação da distribuição online v1.0

29/12/2026 (UTC). A distribuição online foi aprovada para publicação por Luis. O pacote offline pessoal permanece intacto e não é publicado.

- Instalador nativo Windows x64 gerado pelo compilador C# do .NET Framework, com o ZIP de arquivos do aplicativo incorporado; a versão portátil é o mesmo ZIP. Nenhum runtime ou binário externo é incluído nesses arquivos (o executável é o instalador próprio).
- Teste de integridade SHA256 positivo e negativo passou. Teste de extração segura rejeitou travessia, caminhos absolutos e fluxos alternativos. Os downloads do uv, FFmpeg, yt-dlp e Deno são verificados antes de uso; as rodas PySide6 e Shiboken são fixadas por versão e SHA256. O uv obtém Python gerenciado 3.12.16.
- Teste completo com PATH restrito aos diretórios do Windows, em pasta isolada no disco D: contendo espaços. Versão portátil: configuração online dos componentes e conversão de fixture sintética MP4 sem áudio protegido concluídas. Um reset de conexão durante o download inicial do FFmpeg levou à implementação de três tentativas; nova rodada passou.
- Instalador nativo: arquivo EXE executado com destino isolado (modo --test-dir, sem registrar instalação permanente). Instalou Python, Qt, FFmpeg/ffprobe, yt-dlp e Deno; verificação de conversão com a aplicação real, usando fixture sintética, saiu com código 0.
- Registro do atalho de menu Iniciar e entrada de desinstalação testado separadamente em destino de QA, seguido de remoção dos registros temporários. A interface de confirmação de desinstalação não foi homologada em máquina limpa.
- A suíte original passou: Ruff lint/formatação, mypy em 12 fontes, três testes de escala Qt e 39 testes pytest. Sem alteração de lógica de mídia, fila, conversão ou interface.
- Instalador anterior Inno Setup compilava, mas falhou antes de iniciar sem log em teste nesta máquina; foi substituído pelo instalador nativo validado. Os instaladores não têm assinatura digital. Windows 10 e máquina física limpa ainda não foram homologados; disponibilidade de plataformas e downloads externos não é garantida. Nenhuma mídia protegida foi baixada durante a validação.
