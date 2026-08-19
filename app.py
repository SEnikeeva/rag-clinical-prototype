from __future__ import annotations

import html
import json
from pathlib import Path

import streamlit as st

from src.config import CHUNKS_FILE, GUIDELINES_JSONL, OPENAI_API_KEY
from src.generator import generate_answer
from src.retriever import Retriever


EXAMPLE_CASES = [
    "Женщина 67 лет, жалобы на одышку, кашель с мокротой, температура 38.2, слабость, сатурация 91%, боль в грудной клетке при дыхании. В анамнезе ХОБЛ.",
    "Мужчина 58 лет, давящая боль за грудиной 40 минут, иррадиация в левую руку, холодный пот, АД 165/95, сахарный диабет 2 типа.",
    "Женщина 44 года, кашель, свистящее дыхание, эпизоды одышки ночью, аллергический ринит в анамнезе, температуры нет.",
]


APP_CSS = """
<style>
    :root {
        --app-bg: #f6f8fb;
        --panel-bg: #ffffff;
        --text-main: #172033;
        --text-muted: #667085;
        --line-soft: #e4e9f2;
        --accent: #176b87;
        --accent-soft: #e7f3f6;
        --warning-bg: #fff7e6;
        --warning-line: #f0c36a;
    }

    .stApp {
        background:
            radial-gradient(circle at top left, rgba(23, 107, 135, .08), transparent 30rem),
            var(--app-bg);
    }

    .block-container {
        max-width: 1180px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    h1, h2, h3 {
        color: var(--text-main);
        letter-spacing: 0;
    }

    h1 {
        font-size: clamp(1.9rem, 3.3vw, 2.8rem);
        line-height: 1.04;
        margin-bottom: .7rem;
    }

    h2 {
        font-size: 1.45rem;
        margin-top: .35rem;
    }

    h3 {
        font-size: 1.05rem;
    }

    p, li, label, [data-testid="stMarkdownContainer"] {
        color: var(--text-main);
    }

    [data-testid="stSidebar"] {
        background: #ffffff;
        border-right: 1px solid var(--line-soft);
    }

    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {
        font-size: 1rem;
    }

    .app-hero {
        background: linear-gradient(135deg, #ffffff 0%, #f1f7f9 100%);
        border: 1px solid var(--line-soft);
        border-radius: 8px;
        padding: 1.5rem;
        margin-bottom: 1.15rem;
        box-shadow: 0 16px 40px rgba(32, 46, 70, .07);
    }

    .app-hero p {
        max-width: 760px;
        color: var(--text-muted);
        font-size: 1.03rem;
        line-height: 1.55;
        margin-bottom: 1rem;
    }

    .app-hero h1 {
        font-size: clamp(1.9rem, 3.3vw, 2.8rem) !important;
        line-height: 1.08 !important;
        margin: .45rem 0 .75rem !important;
    }

    .hero-actions {
        display: flex;
        flex-wrap: wrap;
        gap: .5rem;
    }

    .chip {
        display: inline-flex;
        align-items: center;
        min-height: 2rem;
        padding: .35rem .7rem;
        border-radius: 999px;
        border: 1px solid #cbdfea;
        background: #ffffff;
        color: #24495a;
        font-size: .86rem;
        font-weight: 600;
    }

    .notice {
        border: 1px solid var(--warning-line);
        border-left: 5px solid var(--warning-line);
        background: var(--warning-bg);
        border-radius: 8px;
        padding: .85rem 1rem;
        margin: .7rem 0 1.15rem;
        color: #704d00;
        font-size: .95rem;
    }

    .section-title {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: .8rem;
        margin: .45rem 0 .3rem;
    }

    .section-kicker {
        color: var(--accent);
        font-size: .78rem;
        font-weight: 700;
        letter-spacing: .05em;
        text-transform: uppercase;
        margin-bottom: .2rem;
    }

    .muted {
        color: var(--text-muted);
        font-size: .94rem;
        line-height: 1.5;
    }

    .metric-card {
        min-height: 104px;
        border: 1px solid var(--line-soft);
        border-radius: 8px;
        background: var(--panel-bg);
        padding: 1rem;
    }

    .metric-card strong {
        display: block;
        color: var(--text-main);
        font-size: 1.55rem;
        line-height: 1.15;
        margin-bottom: .28rem;
    }

    .metric-card span {
        color: var(--text-muted);
        font-size: .88rem;
        line-height: 1.35;
    }

    .source-card {
        min-height: 138px;
        border: 1px solid var(--line-soft);
        border-radius: 8px;
        background: var(--panel-bg);
        padding: .95rem 1rem;
        margin-bottom: .65rem;
    }

    .source-card a {
        color: var(--accent);
        font-weight: 700;
        text-decoration: none;
    }

    .source-meta {
        color: var(--text-muted);
        font-size: .84rem;
        margin-top: .55rem;
    }

    .empty-panel {
        border: 1px dashed #c7d4e6;
        border-radius: 8px;
        background: rgba(255, 255, 255, .7);
        padding: 1rem;
    }

    .stButton > button,
    button[data-testid="stBaseButton-primary"] {
        border-radius: 8px;
        min-height: 2.75rem;
        font-weight: 700;
        border: 1px solid #145a71;
        background: var(--accent) !important;
        color: #ffffff !important;
        box-shadow: 0 8px 18px rgba(23, 107, 135, .13);
    }

    .stButton > button:hover,
    .stButton > button:focus,
    button[data-testid="stBaseButton-primary"]:hover,
    button[data-testid="stBaseButton-primary"]:focus {
        background: #145a71 !important;
        border-color: #10495c !important;
        color: #ffffff !important;
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: .35rem;
        border-bottom: 1px solid var(--line-soft);
    }

    .stTabs [data-baseweb="tab"] {
        border-radius: 8px 8px 0 0;
        padding: .6rem .85rem;
    }

    div[data-testid="stExpander"] {
        border: 1px solid var(--line-soft);
        border-radius: 8px;
        background: #ffffff;
    }

    textarea {
        border-radius: 8px !important;
    }

    @media (max-width: 760px) {
        .block-container {
            padding-left: 1rem;
            padding-right: 1rem;
            padding-top: 3rem;
        }

        .app-hero {
            padding: 1.1rem;
        }

        .app-hero h1 {
            font-size: 1.72rem !important;
            line-height: 1.16 !important;
        }

        .app-hero p {
            font-size: .96rem;
        }

        .metric-card {
            min-height: auto;
        }
    }
</style>
"""


@st.cache_resource(show_spinner=False)
def get_retriever() -> Retriever:
    return Retriever()


@st.cache_data(show_spinner=False)
def load_metadata() -> list[dict]:
    if not GUIDELINES_JSONL.exists():
        return []
    return [
        json.loads(line)
        for line in GUIDELINES_JSONL.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def unique_values(rows: list[dict], key: str) -> list[str]:
    values = sorted({str(row.get(key) or "") for row in rows if row.get(key)})
    return ["Все"] + values


def topic_values(rows: list[dict]) -> list[str]:
    values = set()
    for row in rows:
        values.add(row.get("title") or "")
        for code in row.get("mkb10") or []:
            values.add(str(code))
    return ["Все"] + sorted(v for v in values if v)


def render_css() -> None:
    st.markdown(APP_CSS, unsafe_allow_html=True)


def render_metric(value: str, label: str) -> None:
    st.markdown(
        f"""
        <div class="metric-card">
            <strong>{value}</strong>
            <span>{label}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_hero() -> None:
    st.markdown(
        """
        <section class="app-hero">
            <div class="section-kicker">Клинический поиск по КР РФ</div>
            <h1>RAG-помощник первичного приема</h1>
            <p>
                Введите описание пациента, выберите параметры поиска и получите
                черновой ответ с привязкой к найденным клиническим рекомендациям.
                Главное действие на странице — анализ клинического случая.
            </p>
            <div class="hero-actions">
                <span class="chip">1. Описание случая</span>
                <span class="chip">2. Поиск по корпусу</span>
                <span class="chip">3. Ответ и источники</span>
            </div>
        </section>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <div class="notice">
            Демонстрационный прототип: не является медицинским изделием,
            не ставит диагноз и не заменяет клиническое решение врача.
        </div>
        """,
        unsafe_allow_html=True,
    )


def chunk_score(chunk: dict) -> float:
    return float(chunk.get("score", chunk.get("hybrid_score", 0)) or 0)


def esc(value: object) -> str:
    return html.escape(str(value or ""), quote=True)


def render_sources(chunks: list[dict]) -> None:
    seen: set[str] = set()
    sources: list[dict] = []
    for chunk in chunks:
        meta = chunk["metadata"]
        key = meta["url"]
        if key in seen:
            continue
        seen.add(key)
        sources.append(meta)

    if not sources:
        st.info("Источники не найдены.")
        return

    columns = st.columns(2)
    for idx, meta in enumerate(sources):
        with columns[idx % 2]:
            mkb = ", ".join(meta.get("mkb10") or []) or "МКБ-10 не указан"
            age = meta.get("age_category") or "возраст не указан"
            title = esc(meta.get("title") or "Клиническая рекомендация")
            url = esc(meta.get("url"))
            st.markdown(
                f"""
                <div class="source-card">
                    <a href="{url}" target="_blank">{title}</a>
                    <div class="source-meta">{esc(mkb)}<br>{esc(age)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_loaded_guidelines(metadata: list[dict]) -> None:
    if not metadata:
        st.info("Metadata пока не загружены.")
        return

    rows = [
        {
            "Клиническая рекомендация": row.get("title"),
            "МКБ-10": ", ".join(row.get("mkb10") or []),
            "Возраст": row.get("age_category") or "не указан",
            "Ссылка": row.get("url"),
        }
        for row in metadata
    ]
    st.dataframe(rows, hide_index=True, width="stretch")


def main() -> None:
    st.set_page_config(page_title="RAG-прототип поддержки первичного приема по КР РФ", layout="wide")
    render_css()

    metadata = load_metadata()
    chunks_count = sum(1 for _ in CHUNKS_FILE.open(encoding="utf-8")) if CHUNKS_FILE.exists() else 0

    with st.sidebar:
        st.header("Параметры анализа")
        st.caption("Настройте глубину поиска и фильтры корпуса перед запуском.")

        top_k = st.slider("Фрагментов в подборке", 3, 12, 6)
        search_mode = st.radio("Режим поиска", ["hybrid", "vector"], horizontal=True)

        gen_options = ["local/template"]
        if OPENAI_API_KEY:
            gen_options.append("OpenAI API")
        generation_mode = st.radio("Режим генерации", gen_options)

        st.divider()
        st.subheader("Фильтры корпуса")
        age_filter = st.selectbox("Возрастная категория", unique_values(metadata, "age_category"))
        topic_filter = st.selectbox("Тема / МКБ-10", topic_values(metadata))

        st.divider()
        st.subheader("Состояние корпуса")
        st.caption(f"Документов: {len(metadata)}")
        st.caption(f"Фрагментов в индексе: {chunks_count}")

    render_hero()

    stats_cols = st.columns(3)
    with stats_cols[0]:
        render_metric(str(len(metadata)), "загруженных клинических рекомендаций")
    with stats_cols[1]:
        render_metric(str(chunks_count), "поисковых фрагментов в индексе")
    with stats_cols[2]:
        render_metric("3", "шага: описание, поиск, проверка источников")

    st.markdown("### Клинический случай")
    input_col, guide_col = st.columns([1.65, 1], gap="large")

    with input_col:
        example = st.selectbox("Тестовый пример", ["Свой случай"] + EXAMPLE_CASES)
        default_text = "" if example == "Свой случай" else example
        case = st.text_area(
            "Описание пациента",
            value=default_text,
            height=190,
            placeholder="Возраст, жалобы, витальные показатели, анамнез, ключевые симптомы и уже выполненные обследования.",
        )
        run_analysis = st.button("Проанализировать случай", type="primary", width="stretch")

    with guide_col:
        st.markdown(
            """
            <div class="empty-panel">
                <div class="section-kicker">Что вводить</div>
                <div class="muted">
                    Достаточно короткого клинического описания: кто пациент,
                    что беспокоит, важные показатели, анамнез и настораживающие
                    признаки. Фильтры и глубина поиска находятся слева.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        with st.expander("Как читать результат"):
            st.write(
                "Сначала посмотрите вкладку с ответом, затем проверьте источники "
                "и раскрытые фрагменты КР. Все формулировки нужно сверять с оригинальными документами."
            )

    if run_analysis:
        if not case.strip():
            st.error("Введите описание клинического случая.")
            return
        try:
            retriever = get_retriever()
        except Exception as exc:
            st.error(f"Индекс не готов: {exc}")
            st.info("Запустите: python scripts/fetch_guidelines.py && python scripts/process_guidelines.py && python scripts/build_index.py")
            return

        filters = {"age_category": age_filter, "topic": topic_filter}
        with st.spinner("Ищу релевантные фрагменты КР..."):
            chunks = retriever.search(case, top_k=top_k, mode=search_mode, filters=filters)
        answer = generate_answer(case, chunks, mode=generation_mode)

        st.markdown("### Результат анализа")
        answer_tab, sources_tab, chunks_tab = st.tabs(["Ответ", "Источники", "Фрагменты КР"])

        with answer_tab:
            st.markdown(answer)

        with sources_tab:
            render_sources(chunks)

        with chunks_tab:
            for idx, chunk in enumerate(chunks, start=1):
                meta = chunk["metadata"]
                title = meta.get("title", "Клиническая рекомендация")
                section = chunk.get("section") or "раздел не указан"
                with st.expander(f"{idx}. {title} · {section}"):
                    st.caption(f"Релевантность: {chunk_score(chunk):.3f} · {meta.get('url')}")
                    st.write(chunk["text"][:2500])
    else:
        st.markdown("### После анализа")
        st.markdown(
            """
            <div class="empty-panel">
                <div class="muted">
                    Здесь появятся три вкладки: краткий ответ, список найденных
                    рекомендаций и исходные фрагменты, на которые опирается система.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("### Корпус рекомендаций")
    catalog_tab, about_tab = st.tabs(["Загруженные КР", "О прототипе"])
    with catalog_tab:
        with st.expander("Показать таблицу загруженных документов", expanded=False):
            render_loaded_guidelines(metadata)

    with about_tab:
        st.markdown(
            """
            <div class="empty-panel">
                <div class="muted">
                    Прототип ищет по локально загруженным клиническим рекомендациям РФ
                    и формирует черновую подсказку для проверки специалистом.
                    Качество ответа зависит от полноты корпуса и корректности исходных документов.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


if __name__ == "__main__":
    main()
