from __future__ import annotations

from bs4 import BeautifulSoup


def html_to_text(html: str) -> str:
    soup = BeautifulSoup(html or "", "html.parser")
    for tag in soup(["script", "style", "img"]):
        tag.decompose()
    text = soup.get_text("\n")
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())


def sections_to_text(sections: list[dict]) -> str:
    blocks: list[str] = []
    for section in sections or []:
        title = section.get("title") or section.get("id") or "Раздел"
        content = html_to_text(section.get("content") or "")
        if content:
            blocks.append(f"# {title}\n{content}")
    return "\n\n".join(blocks)

