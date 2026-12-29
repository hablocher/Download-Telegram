# Regras do Projeto

- **Segurança da conta Telegram (anti-ban):** sempre utilizar os meios/RPCs oficiais utilizados pelo cliente oficial do Telegram (ex.: `messages.searchGlobal` via `client.iter_messages(None, ...)` para busca global, `offset_date` / `offset_id` nativos, conexão única `TelegramClient`, intervalos com *jitter* e tratamento conservador de `FloodWaitError` com redução automática de concorrência para 1). Evitar padrões agressivos de scraping ou múltiplas conexões paralelas.
