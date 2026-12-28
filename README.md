# Telegram → Calibre Downloader

Aplicativo desktop em **Python + PyQt6 + Telethon + SQLite** para baixar arquivos de múltiplos canais do Telegram com controle anti-flood (**Round-Robin**), varredura por período e integração opcional com bibliotecas **Calibre**.

## Recursos

- **Multicanal com configuração individual**: pasta de download, extensões permitidas por categoria (E-books, Documentos, Quadrinhos, Áudio, Compactados, Imagens, Vídeos/Filmes/Séries e Legendas), delay, próximo ID e opção **Importar automaticamente para o Calibre**.
- **Descoberta automática de canais**: busca em tempo real nos canais assinados pela conta Telegram e captura automática do último ID de mensagem ao adicionar um novo canal.
- **Agendador Round-Robin anti-flood**: 1 única conexão Telethon, alternando entre os canais ativos com intervalo global configurável + *jitter* aleatório, limite opcional por sessão e fila local do Calibre em background.
- **Varredura por datas em 3 etapas**: coleta os nomes das extensões configuradas → verifica no SQLite e no Calibre (`metadata.db` em modo somente leitura, funciona mesmo com o Calibre aberto) → baixa somente os não importados.
- **Controle em SQLite**: chave composta `(channel_id, message_id)` evitando colisão entre canais, histórico de varreduras com retenção automática e migração segura.
- **Arquivos grandes e segurança**: progresso em `%` / `MB` / `MB/s`, retry automático para quedas de rede, checagem de espaço em disco, cancelamento instantâneo (`Ctrl-C`) e sanitização de nomes (incluindo nomes reservados do Windows).

## Instalação

```bash
pip install -r requirements.txt
```

Para desenvolvimento e testes:

```bash
pip install -r requirements-dev.txt
```

## Configuração

1. Copie `config.ini.example` para `config.ini`.
2. Preencha `api_id` e `api_hash` (obtidos em https://my.telegram.org).
   - Opcionalmente, você pode usar as variáveis de ambiente `TELEGRAM_API_ID` e `TELEGRAM_API_HASH` (elas têm prioridade sobre o `config.ini`).

## Como executar

- **Interface gráfica (recomendado):**
  ```bat
  run_gui.cmd
  ```
  ou:
  ```bash
  python app_gui.py
  ```
- **CLI (executa Round-Robin nos canais ativos do SQLite):**
  ```bash
  python download_arquivos_telegram.py
  ```

## Testes

```bash
QT_QPA_PLATFORM=offscreen pytest -v
```
