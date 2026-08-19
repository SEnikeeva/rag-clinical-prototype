# RAG-прототип поддержки первичного приема по КР РФ

Локальный демонстрационный прототип RAG-системы для поиска по клиническим рекомендациям Российской Федерации из официального рубрикатора Минздрава РФ: https://cr.minzdrav.gov.ru/.

Прототип помогает врачу первичного звена осторожно сопоставить описание пациента с загруженным корпусом КР: возможные диагностические направления, что уточнить, какие обследования и красные флаги встречаются в найденных фрагментах, и на какие источники это опирается. Он не ставит окончательный диагноз и не заменяет врача.

## Быстрый запуск

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python scripts/fetch_guidelines.py
python scripts/process_guidelines.py
python scripts/build_index.py

streamlit run app.py
```

## Как скачать КР РФ

Скрипт `scripts/fetch_guidelines.py` обращается к публичным эндпоинтам рубрикатора:

- список действующих КР: `https://apicr.minzdrav.gov.ru/api.ashx?op=GetJsonClinrecsFilterV2`;
- карточка/HTML-разделы КР: `GetClinrec2&id=<code_version>`;
- PDF: `GetClinrecPdf&id=<code_version>`.

По умолчанию выбирается ограниченный корпус по темам: внебольничная пневмония, ХОБЛ, бронхиальная астма, ХСН, артериальная гипертензия, ОКС/инфаркт, сахарный диабет, грипп/ОРВИ, бронхит, тромбоэмболические темы.

Ограничить размер корпуса:

```bash
python scripts/fetch_guidelines.py --limit 12
```

Исходные файлы сохраняются в `data/raw_guidelines/`, metadata — в `data/metadata/guidelines.jsonl`.

## Ручное добавление URL

Если автоматический сбор сайта изменился или нужна конкретная КР, создайте файл:

```text
data/metadata/manual_guideline_urls.txt
```

Добавьте по одному URL или ID на строку:

```text
https://cr.minzdrav.gov.ru/preview-cr/714_2
https://cr.minzdrav.gov.ru/view-cr/603_3
359_3
```

После этого снова выполните `python scripts/fetch_guidelines.py`.

## Построение индекса

```bash
python scripts/process_guidelines.py
python scripts/build_index.py
```

Очищенные тексты сохраняются в `data/processed_guidelines/`. Индекс FAISS, BM25 и чанки сохраняются в `data/index/`.

## OpenAI API-режим

Локальный режим `local/template` работает без внешнего API. Для LLM-ответа через OpenAI:

```bash
cp .env.example .env
```

Заполните `OPENAI_API_KEY` в `.env`. Ключ читается из окружения и не хранится в коде.

## Ограничения

- Прототип не является медицинским изделием.
- Не заменяет врача и клиническое решение специалиста.
- Качество ответа зависит от полноты загруженного корпуса.
- Возможны ошибки парсинга HTML/PDF и потери контекста разделов.
- Ответы должны проверяться специалистом по оригинальным КР.
- Demo-документы не создаются автоматически и не смешиваются с реальными КР; использовать их следует только как явно помеченный fallback.

