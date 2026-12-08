# Микросервис для запросов к LLM

Домашнее задание № 2. Сервис принимает `POST /ask` на порту 5555, отправляет `query` как сообщение пользователя в OpenAI-совместимый API Chat Completions и возвращает текст модели в поле `answer`. [Документация Chat Completions](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create).

## Запуск в Docker

Выполните из корня проекта.

```bash
cp .env.example .env
```

Заполните `.env` параметрами запущенного сервера модели.

| Переменная | Значение |
| --- | --- |
| `OPENAI_BASE_URL` | Базовый URL API, обычно с окончанием `/v1`. Сервис сам добавляет `/chat/completions`. |
| `OPENAI_MODEL` | Имя модели, которое принимает сервер. В ноутбуке семинара оно задано параметром `--served-model-name qwen`. |
| `OPENAI_API_KEY` | Ключ API. Оставьте пустым, если сервер принимает запросы без авторизации. |

Шаблон рассчитан на Docker Desktop на macOS и сервер модели на Mac на порту 8000. Если модель запущена на другой машине, укажите её адрес, доступный из контейнера. Для облачного OpenAI API укажите `https://api.openai.com/v1`, имя модели и действующий ключ. [Сетевые возможности Docker Desktop](https://docs.docker.com/desktop/features/networking/networking-how-tos/#i-want-to-connect-from-a-container-to-a-service-on-the-host).

```bash
docker build -t llm-ask-proxy .
docker run --rm --name llm-ask-proxy -p 5555:5555 --env-file .env llm-ask-proxy
```

В другом терминале отправьте запрос.

```bash
curl -i -X POST http://localhost:5555/ask \
  -H 'Content-Type: application/json' \
  -d '{"query": "почему трава зелёная"}'
```

При успешном запросе сервис возвращает HTTP 200 и JSON вида `{"answer":"текст ответа модели"}`. Пустой `query` или некорректный JSON приводит к HTTP 400. Если API модели недоступен или не возвращает текст, сервис отвечает HTTP 502.
