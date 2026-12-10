#!/usr/bin/env python3
"""kb.py — 찾기, 읽기, 색인, 점검, 그리고 밖에서 묻는 문(MCP, HTTP).

표준 라이브러리만 쓴다. 상태를 저장하지 않는다. 이 파일을 지워도 레포는 그대로 쓸 수 있다.

    python3 kb.py search "첫 5초 훅"     찾기
    python3 kb.py get <이름>             한 쪽 읽기
    python3 kb.py index                  index.md 다시 쓰기
    python3 kb.py check                  어긋난 곳 점검
    python3 kb.py file <inbox 파일> --name <이름> --whose external
                                         inbox의 원문을 sources/…/raw/로 옮기기 (빈 파일은 지운다)
    python3 kb.py mcp                    MCP 서버 (stdio)
    python3 kb.py serve                  HTTP 서버 (/search, /get, /mcp)
"""
from __future__ import annotations

import argparse
import datetime
import functools
import hashlib
import hmac
import json
import os
import re
import shutil
import sys
import unicodedata
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

VERSION = "0.1.6"
TIERS = ("notes", "wiki", "sources", "outputs")
OUTSIDE = ("notes", "wiki")  # 밖(MCP, HTTP)에 기본으로 보이는 층
LABEL = {"notes": "노트", "wiki": "위키", "sources": "원천", "outputs": "결과물"}
STATUS = ("seed", "tested", "retired")
WEIGHT = {"tested": 1.5, "seed": 1.2, "wiki": 1.1, "outputs": 0.9, "sources": 0.8, "retired": 0.3, "link": 0.3}
LINK = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
SPLIT = re.compile(r"[\s,.;:!?()\[\]{}\"'“”‘’·/|]+")
# 조사. a는 어느 글자 뒤에나, c는 받침 있는 글자 뒤에만, v는 받침 없는 글자 뒤에만 붙는다.
JOSA = sorted([(j, "a") for j in ("에게서", "에서", "에게", "한테", "까지", "부터", "처럼", "보다",
                                  "의", "에", "도", "만")]
              + [(j, "c") for j in ("이라는", "이라고", "으로", "이나", "이란", "은", "이", "을", "과")]
              + [(j, "v") for j in ("라는", "라고", "로", "나", "란", "는", "가", "를", "와")],
              key=lambda x: -len(x[0]))
STOP ={"어떻게", "무엇", "무엇을", "뭐", "왜", "방법", "법", "대해", "대한", "관련", "하는", "있는", "것",
        "the", "a", "an", "of", "to", "for", "and", "in", "on", "is", "how", "what"}
PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")
MAX_BODY = 4 * 1024 * 1024  # HTTP로 받는 요청 하나의 크기 한도
GUIDE = ("층을 보고 믿는다. 노트·tested는 한 번 이상 써 보고 결과를 적은 주장이다(맞았다는 뜻은 아니다. "
         "어디까지 맞았는지는 그 노트의 '써 본 기록'에 있다). 노트·seed는 아직 안 써 본 주장, "
         "위키는 여러 원천이 말한 것을 기계가 엮은 것, 원천은 한 사람이 한 말이다. "
         "'엇갈림'이 붙은 위키 쪽은 원천끼리 말이 다르다.")


# ---------------------------------------------------------------- 읽기

def nfc(text: str) -> str:
    """한글을 한 가지 꼴로 맞춘다. macOS의 파일 이름은 풀어 쓴 꼴(NFD)일 때가 있다."""
    return unicodedata.normalize("NFC", text)


def parse(text: str):
    """맨 위 frontmatter와 본문을 나눈다. 값은 한 줄(`키: 값`, `키: [a, b]`)이거나
    Obsidian이 쓰는 꼴처럼 다음 줄부터 `- 항목`이 이어지는 목록이다."""
    text = nfc(text.lstrip("﻿"))
    meta, body = {}, text
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            open_list = None  # 값이 빈 채로 끝난 키. 다음 줄의 `- 항목`을 받는다
            for line in text[3:end].splitlines():
                item = re.match(r"^\s*-\s+(.+)$", line)
                if item and open_list:
                    meta[open_list].append(item.group(1).strip().strip("'\""))
                    continue
                m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
                if not m:
                    continue
                key, val = m.group(1), m.group(2).strip()
                open_list = None
                if val.startswith("[") and val.endswith("]"):
                    val = [x.strip().strip("'\"") for x in val[1:-1].split(",") if x.strip()]
                elif not val:
                    val, open_list = [], key
                else:
                    val = val.strip("'\"")
                meta[key] = val
            rest = text[end + 4:]
            body = rest.split("\n", 1)[1] if "\n" in rest else ""
    return meta, body.lstrip("\n")


def risky(text: str) -> list:
    """따옴표 없이 적어서 다른 YAML 읽개(Obsidian 등)가 못 읽거나 잘라 읽는 머리말 값. [(키, 까닭)].
    이 파일의 parse()는 그런 값도 읽지만, 같은 파일을 여는 다른 도구는 속성을 통째로 버리기도 한다."""
    text = nfc(text.lstrip("﻿"))
    end = text.find("\n---", 3) if text.startswith("---") else -1
    found, key = [], ""
    for line in text[3:end].splitlines() if end != -1 else []:
        item = re.match(r"^\s*-\s+(.+)$", line)
        m = None if item else re.match(r"^([A-Za-z_][\w-]*):[ \t]*(.*)$", line)
        if m:
            key, val = m.group(1), m.group(2).strip()
        elif item and key:
            val = item.group(1).strip()
        else:
            continue
        flow = val.startswith("[") and val.endswith("]")
        for v in ([x.strip() for x in val[1:-1].split(",")] if flow else [val]):
            if not v or v[0] in "\"'":
                continue
            if v[0] in "@`!&*|>%{#" or (v[0] == "[" and not flow) or v.startswith("- "):
                why = f"'{v[0]}'로 시작한다"
            elif ": " in v:
                why = "': '가 들었다"
            elif v.endswith(":"):
                why = "':'로 끝난다"
            elif " #" in v:
                why = "' #'부터 주석으로 잘린다"
            else:
                continue
            if (key, why) not in found:
                found.append((key, why))
    return found


def target(raw: str) -> str:
    """링크나 id를 파일 이름으로 바꾼다. `[[폴더/이름.md]]`도 이름이고, 그림·PDF 같은 첨부는 빈 문자열이다."""
    name = nfc(raw).strip().split("/")[-1]
    if name.lower().endswith(".md"):
        return name[:-3]
    return "" if re.search(r"\.(?=[0-9]*[A-Za-z])[A-Za-z0-9]{2,5}$", name) else name


class Doc:
    def __init__(self, root: Path, path: Path, tier: str):
        self.path, self.tier, self.slug = path, tier, nfc(path.stem)
        self.parts = tuple(nfc(p) for p in path.relative_to(root).parts)
        self.rel = "/".join(self.parts)
        self.confidential = "confidential" in self.parts
        self.meta, self.body = parse(path.read_text(encoding="utf-8", errors="replace"))
        m = re.search(r"^#\s+(.+)$", self.body, re.M)
        self.title = m.group(1).strip() if m else self.slug
        self._cache = self._links = None

    def get(self, key: str) -> str:
        val = self.meta.get(key, "")
        return ", ".join(val) if isinstance(val, list) else str(val)

    def values(self, key: str) -> list:
        """목록 값. `uses`처럼 `[[이름]]`으로 적은 항목은 이름만 남긴다. 링크로 적어야 Obsidian이 선을 긋는다."""
        val = self.meta.get(key, [])
        val = val if isinstance(val, list) else [val] if val else []
        return [target(LINK.sub(r"\1", x)) if "[[" in x else x for x in val]

    @property
    def kind(self) -> str:
        """가중치를 고르는 열쇠. 노트는 status, 나머지는 층. 주소만 들어온 원천("링크만: …")은 따로 본다."""
        if self.tier == "notes":
            return self.get("status") if self.get("status") in STATUS else "seed"
        if self.tier == "sources" and self.get("summary").lstrip().startswith("링크만"):
            return "link"
        return self.tier

    @property
    def label(self) -> str:
        if self.tier == "notes":
            return f"노트·{self.kind}"
        if self.tier in ("sources", "outputs") and len(self.parts) > 2:
            return f"{LABEL[self.tier]}·{self.parts[1]}"
        return LABEL[self.tier]

    @property
    def date(self) -> str:
        val = self.get("updated") or self.get("date")
        if not val:
            m = re.match(r"(\d{4}-\d{2}-\d{2})", self.slug)
            val = m.group(1) if m else ""
        return val

    @property
    def conflicts(self) -> int:
        m = re.search(r"^##\s*엇갈리는 곳\s*\n(.*?)(?=^##\s|\Z)", self.body, re.M | re.S)
        return len(re.findall(r"^- \S", m.group(1), re.M)) if m else 0

    @property
    def links(self) -> set:
        if self._links is None:
            self._links = {target(x) for x in LINK.findall(self.body)} - {""}
        return self._links

    def texts(self):
        """(머리, 본문, 머리-띄어쓰기 없음, 본문-띄어쓰기 없음) 소문자."""
        if self._cache is None:
            head = " ".join([self.slug.replace("-", " "), self.title, self.get("summary"),
                             self.get("aliases"), self.get("domains")]).lower()
            body = self.body.lower()
            self._cache = (head, body, re.sub(r"\s+", "", head), re.sub(r"\s+", "", body))
        return self._cache


def load(root: Path, tiers=TIERS, confidential=False) -> list:
    docs = []
    for tier in tiers:
        base = root / tier
        if not base.is_dir():
            continue
        home = base.resolve()
        for path in sorted(base.rglob("*.md")):
            if path.name.startswith((".", "_")):
                continue
            real = path.resolve()
            if home not in real.parents:  # 층 밖(me/, 다른 층)을 가리키는 링크 파일은 읽지 않는다
                continue
            parts = path.relative_to(root).parts + real.relative_to(home).parts
            if "raw" in parts:
                continue
            secret = "confidential" in parts  # 링크가 가리키는 진짜 자리까지 본다
            if secret and not confidential:
                continue
            doc = Doc(root, path, tier)
            doc.confidential = secret
            docs.append(doc)
    return docs


# ---------------------------------------------------------------- 찾기

def strip_josa(term: str) -> str:
    """끝에 붙은 조사 하나를 뗀다. 뗄 것이 없으면 빈 문자열."""
    for josa, kind in JOSA:
        if not term.endswith(josa) or len(term) <= len(josa):
            continue
        code = ord(term[-len(josa) - 1]) - 0xAC00
        final = code % 28 if 0 <= code < 11172 else -1  # 앞 글자의 받침. 0은 없음, -1은 한글이 아님
        if kind == "c" and final == 0:  # "차이"의 "이"는 조사가 아니다
            continue
        if kind == "v" and final > 0 and not (josa == "로" and final == 8):
            continue
        stem = term[:-len(josa)]
        if len(stem) == 1 and kind == "a":  # "지도", "회의"를 한 글자로 줄이지 않는다
            continue
        return stem
    return ""


def variants(term: str):
    """낱말과, 조사를 뗀 꼴. (꼴, 가중치)"""
    out = [(term, 1.0)]
    if re.search(r"[가-힣]", term):
        stem, weight = term, 1.0
        for _ in range(2):  # "에서는", "만의"처럼 겹친 조사까지
            stem = strip_josa(stem)
            if not stem:
                break
            weight *= 0.9
            out.append((stem, weight if len(stem) > 1 else 0.5))
    elif len(term) > 3 and term.endswith("s"):
        out.append((term[:-1], 0.9))
    return out


@functools.lru_cache(maxsize=None)
def word(form: str):
    """영문·숫자 낱말은 낱말이 시작하는 곳에서만 맞춘다. 'ai'가 'email'에 걸리지 않게.
    세 글자까지는 낱말 전체가 같아야 한다(복수형 s는 봐준다). 한글이 섞인 말은 None."""
    if not form.isascii() or not re.search(r"[a-z0-9]", form):
        return None
    tail = r"(?:s|es)?(?![a-z0-9])" if len(form) <= 3 else ""
    return re.compile(r"(?<![a-z0-9])" + re.escape(form) + tail)


def score(doc: Doc, terms: list, phrase: str) -> float:
    head, body, head_ns, body_ns = doc.texts()
    total, matched = 0.0, 0
    for term in terms:
        best = 0.0
        for form, weight in variants(term):
            s, rx = 0.0, word(form)
            if rx:
                in_head, n = bool(rx.search(head)), len(rx.findall(body))
            else:
                in_head, n = form in head or form in head_ns, body.count(form) or body_ns.count(form)
            if in_head:
                s += 4.0
            if n:
                s += min(n, 5) * 0.5
            best = max(best, s * weight)
        if best:
            matched += 1
        total += best
    if not matched:
        return 0.0
    if len(terms) > 1:  # 띄어쓰기만 다른 같은 말
        total += 3.0 if phrase in head_ns else 1.5 if phrase in body_ns else 0.0
    total *= 0.5 + 0.5 * matched / len(terms)
    return round(total * WEIGHT.get(doc.kind, 1.0), 2)


def search(docs: list, query: str, domain: str = "", limit: int = 8) -> list:
    terms = [t for t in SPLIT.split(nfc(query).lower()) if t]
    terms = [t for t in terms if t not in STOP] or terms
    if not terms:
        return []
    phrase = "".join(terms)
    pool = [d for d in docs if not (domain and d.tier in ("notes", "wiki") and domain not in d.values("domains"))]
    found = {}  # 이름 -> [점수, 어느 위키 쪽에서 이어졌나]
    for doc in pool:
        s = score(doc, terms, phrase)
        if s:
            found[doc.slug] = [s, ""]
    # 낱말이 달라 직접 안 걸린 노트를 위키가 이어 준다. 위키 쪽의 aliases가 같은 뜻의 말을 모아 두기 때문이다.
    notes = [d for d in pool if d.tier == "notes"]
    for page in [d for d in pool if d.tier == "wiki" and d.slug in found]:
        base = found[page.slug][0] / WEIGHT["wiki"] * 0.6
        for note in notes:
            if note.slug in page.links or page.slug in note.links:
                s = round(base * WEIGHT.get(note.kind, 1.0), 2)
                if s > found.get(note.slug, [0.0])[0]:
                    found[note.slug] = [s, page.slug]
    by_slug = {d.slug: d for d in pool}
    ranked = sorted(found.items(), key=lambda kv: (-kv[1][0], kv[0]))[:max(1, limit)]
    return [entry(by_slug[slug], s, via) for slug, (s, via) in ranked]


def entry(doc: Doc, s: float = 0.0, via: str = "") -> dict:
    out = {"id": doc.slug, "tier": doc.tier, "label": doc.label, "summary": doc.get("summary") or doc.title,
           "date": doc.date, "path": doc.rel, "score": s}
    if doc.tier == "notes":
        out["status"] = doc.kind
    if doc.conflicts:
        out["conflicts"] = doc.conflicts
    if via:
        out["via"] = via
    return out


def show(results: list) -> str:
    if not results:
        return "없음. 같은 뜻의 다른 말로 다시 찾아 본다."
    lines = []
    for i, r in enumerate(results, 1):
        tail = [x for x in (r["date"][:7], f"엇갈림 {r['conflicts']}" if r.get("conflicts") else "") if x]
        suffix = f" ({' · '.join(tail)})" if tail else ""
        via = f"  ← 위키 {r['via']}와 이어진 노트" if r.get("via") else ""
        lines.append(f"{i}. [{r['label']}] {r['id']} — {r['summary']}{suffix}\n   {r['path']}{via}")
    return "\n".join(lines)


def find(docs: list, ident: str):
    slug = target(ident)
    for doc in docs:
        if doc.slug == slug:
            return doc
    return None


def read(doc: Doc, max_lines: int = 0) -> str:
    text = doc.path.read_text(encoding="utf-8", errors="replace")
    if max_lines and max_lines > 0:
        lines = text.splitlines()
        if len(lines) > max_lines:
            text = "\n".join(lines[:max_lines]) + f"\n… ({len(lines) - max_lines}줄 더 있음)"
    return f"[{doc.label}] {doc.rel}\n\n{text}"


# ---------------------------------------------------------------- 색인

def write_index(root: Path) -> str:
    docs = load(root)
    notes = [d for d in docs if d.tier == "notes" and d.kind != "retired"]
    wiki = [d for d in docs if d.tier == "wiki"]
    sources = [d for d in docs if d.tier == "sources"]
    outputs = [d for d in docs if d.tier == "outputs"]
    tested = sum(1 for d in notes if d.kind == "tested")
    out = ["# 홈", "", "> `python3 kb.py index`가 쓰는 파일이다. 손으로 고치지 않는다.", "",
           f"노트 {len(notes)} (써 본 것 {tested} · 씨앗 {len(notes) - tested}) · 위키 {len(wiki)} · "
           f"원천 {len(sources)} · 결과물 {len(outputs)}", ""]
    domains = sorted({x for d in notes + wiki for x in d.values("domains")})
    for dom in domains + [""]:
        mine = sorted((d for d in notes if (dom in d.values("domains") if dom else not d.values("domains"))),
                      key=lambda d: (d.kind != "tested", d.slug))
        pages = sorted((d for d in wiki if (dom in d.values("domains") if dom else not d.values("domains"))),
                       key=lambda d: d.slug)
        if not mine and not pages:
            continue
        out += [f"## {dom or '분야 없음'}", ""]
        if mine:
            out += ["**내 노트**", ""] + [f"- [[{d.slug}]] `{d.kind}` — {d.get('summary')}" for d in mine] + [""]
        if pages:
            out += ["**위키**", ""]
            for d in pages:
                mark = f" · 엇갈림 {d.conflicts}" if d.conflicts else ""
                out.append(f"- [[{d.slug}]] — {d.get('summary')}{mark}")
            out.append("")
    waiting = sorted((d for d in outputs if not d.get("result")), key=lambda d: d.slug)
    if waiting:
        out += ["## 결과를 기다리는 것", ""]
        out += [f"- [[{d.slug}]] — {d.get('hypothesis') or d.get('summary')}"
                + (f" (볼 것: {d.get('check')})" if d.get("check") else "") for d in waiting] + [""]
    recent = sorted(sources, key=lambda d: d.date or d.slug, reverse=True)[:10]
    if recent:
        out += ["## 최근 원천", ""] + [f"- [[{d.slug}]] — {d.get('summary')}" for d in recent] + [""]
    text = "\n".join(out).rstrip() + "\n"
    target = root / "index.md"
    if not target.exists() or target.read_text(encoding="utf-8") != text:
        target.write_text(text, encoding="utf-8")
        return f"index.md를 다시 썼다 (노트 {len(notes)}, 위키 {len(wiki)}, 원천 {len(sources)}, 결과물 {len(outputs)})"
    return "index.md는 바뀐 것이 없다"


# ---------------------------------------------------------------- 넣기

def blank(path: Path) -> bool:
    """글자가 하나도 없는 파일인가. 빈 줄, 공백, BOM만 있어도 그렇다. 읽을 수 없는 것은 빈 파일로 보지 않는다."""
    if path.stat().st_size > 4096:
        return False
    try:
        return not path.read_bytes().decode("utf-8").replace("﻿", "").strip()
    except UnicodeDecodeError:
        return False


def file_raw(root: Path, src: str, name: str, whose: str) -> str:
    """inbox의 원문 하나를 내용 그대로 sources/<누구>/<연도>/raw/로 옮긴다. 빈 파일과 이미 들어온 원문의
    사본은 지운다. inbox 밖은 건드리지 않는다."""
    inbox = (root / "inbox").resolve()
    path = (root / src).resolve() if not Path(src).is_absolute() else Path(src).resolve()
    if inbox not in path.parents or not path.is_file():
        raise ValueError(f"inbox 안의 파일이 아니다: {src}")
    if path.name.startswith("."):
        raise ValueError(f"숨김 파일은 옮기지 않는다: {src}")
    if blank(path):
        path.unlink()
        return f"빈 파일이라 지웠다: inbox/{path.relative_to(inbox).as_posix()}"
    if not name:
        raise ValueError("--name이 필요하다. 예: --name 2026-12-03-creator-c-long-video-intro")
    if "confidential" in path.relative_to(inbox).parts:
        whose = "confidential"  # 비공개 인박스에 있던 것은 무조건 비공개다
    if whose not in ("mine", "external", "confidential"):
        raise ValueError("--whose는 mine, external, confidential 가운데 하나다")
    if not re.fullmatch(r"[0-9a-z]+(-[0-9a-z]+)*", name):
        raise ValueError("이름은 영문 소문자, 숫자, 하이픈만 쓴다")
    def digest(data: bytes) -> str:  # 줄바꿈 방식(CRLF, LF)만 다른 사본도 같은 원문으로 본다
        return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()

    data = path.read_bytes()
    mine, size, slack = digest(data), len(data), data.count(b"\n")
    for old in (root / "sources").rglob("raw/*"):
        if old.is_file() and abs(old.stat().st_size - size) <= slack and digest(old.read_bytes()) == mine:
            path.unlink()
            return f"같은 원문이 이미 있다: {old.relative_to(root).as_posix()}\ninbox의 것은 지웠다. 정리본을 새로 쓰지 않는다."
    if any(d.slug == name for d in load(root, confidential=True)):
        raise ValueError(f"이름이 겹친다: {name}")
    year = name[:4] if re.match(r"\d{4}-", name) else str(datetime.date.today().year)
    folder = root / "sources" / whose / year
    dest = folder / "raw" / (name + path.suffix.lower())
    if dest.exists():
        raise ValueError(f"이미 있는 파일이다: {dest.relative_to(root).as_posix()}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(path), str(dest))
    return (f"원문: {dest.relative_to(root).as_posix()}\n"
            f"정리본을 쓸 곳: {(folder / (name + '.md')).relative_to(root).as_posix()}")


# ---------------------------------------------------------------- 점검

def check(root: Path):
    docs = load(root, confidential=True)
    errors, warns = [], []
    seen = {}
    for d in docs:
        if d.slug in seen:
            errors.append(f"{d.rel}: 이름이 겹친다 ({seen[d.slug]})")
        seen.setdefault(d.slug, d.rel)
    known = set(seen) | {nfc(p.stem) for p in (root / "me").glob("*.md")} | {"index"}
    secret = {d.slug for d in docs if d.confidential}
    today = datetime.date.today().isoformat()
    by_slug = {d.slug: d for d in docs}
    used, proven = set(), set()
    for d in docs:
        if d.tier == "outputs":
            used.update(d.values("uses"))
            if d.get("result"):
                proven.update(d.values("uses"))
                for slug in d.values("uses"):  # 결과가 왔는데 노트로 되돌리지 않은 것
                    note = by_slug.get(slug)
                    if not note or note.tier != "notes" or note.get("status") == "retired":
                        continue
                    if d.slug not in note.links:
                        warns.append(f"{note.rel}: 결과가 적힌 [[{d.slug}]]가 써 본 기록에 없다. 되돌릴 때다")
                    elif note.get("status") == "seed":
                        warns.append(f"{note.rel}: 써 본 결과([[{d.slug}]])가 있는데 아직 seed다")
    for d in docs:
        for key, why in risky(d.path.read_text(encoding="utf-8", errors="replace")):
            warns.append(f"{d.rel}: {key} 값을 큰따옴표로 감싼다. {why} (Obsidian 같은 다른 도구가 못 읽는다)")
        summary = d.get("summary")
        if not summary:
            errors.append(f"{d.rel}: summary가 없다")
        elif len(summary) > 200:
            warns.append(f"{d.rel}: summary가 길다 ({len(summary)}자)")
        for link in sorted(d.links):
            if link not in known:
                errors.append(f"{d.rel}: 없는 파일로 가는 링크 [[{link}]]")
            elif link in secret and not d.confidential:
                msg = f"{d.rel}: 비공개 원천으로 가는 링크 [[{link}]]"
                (errors if d.tier == "wiki" else warns).append(msg)
        if d.tier == "notes":
            status = d.get("status")
            if status not in STATUS:
                errors.append(f"{d.rel}: status가 seed, tested, retired 가운데 하나가 아니다 ('{status}')")
            if status == "tested" and d.slug not in proven:
                warns.append(f"{d.rel}: tested인데 결과가 적힌 결과물이 이 노트를 쓴 적이 없다")
        if d.tier == "wiki":
            m = re.search(r"^##\s*원천들이 말하는 것\s*\n(.*?)(?=^##\s|\Z)", d.body, re.M | re.S)
            lines = re.findall(r"^- .+$", m.group(1), re.M) if m else []
            if len(lines) > 40:
                warns.append(f"{d.rel}: 주장이 {len(lines)}줄이다. 나눌 때가 됐다")
            for line in lines:
                if not LINK.search(line):
                    warns.append(f"{d.rel}: 원천 링크가 없는 줄 — {line[:50]}")
        if d.tier == "sources" and not d.confidential and not d.get("woven"):
            warns.append(f"{d.rel}: 아직 위키에 엮지 않았다 (woven 없음)")
        if d.tier == "outputs":
            if not d.values("uses"):
                warns.append(f"{d.rel}: uses가 비어 있다")
            if not d.get("hypothesis"):
                warns.append(f"{d.rel}: hypothesis가 없다")
            for slug in d.values("uses"):
                if slug not in known:
                    errors.append(f"{d.rel}: uses에 없는 파일 이름 '{slug}'")
            if not d.get("result"):
                due = re.search(r"\d{4}-\d{2}-\d{2}", d.get("check"))
                if due and due.group(0) <= today:
                    warns.append(f"{d.rel}: 결과를 볼 날({due.group(0)})이 지났다")
    for raw in sorted((root / "sources").rglob("raw/*")):  # 넣다가 끊기면 원문만 옮겨지고 정리본이 없다
        if raw.is_file() and not raw.name.startswith(".") and not (raw.parent.parent / (raw.stem + ".md")).is_file():
            warns.append(f"{raw.relative_to(root).as_posix()}: 원문만 있고 정리본이 없다. 넣다가 끊긴 것이다")
    notes = [d for d in docs if d.tier == "notes"]
    live = [d for d in notes if d.get("status") != "retired"]
    unused = sorted(d.slug for d in live if d.slug not in used)
    outputs = [d for d in docs if d.tier == "outputs"]
    stats = (f"노트 {len(notes)} (tested {sum(1 for d in notes if d.get('status') == 'tested')}, "
             f"seed {sum(1 for d in notes if d.get('status') == 'seed')}, "
             f"retired {sum(1 for d in notes if d.get('status') == 'retired')}) · "
             f"위키 {sum(1 for d in docs if d.tier == 'wiki')} · "
             f"원천 {sum(1 for d in docs if d.tier == 'sources')} · "
             f"결과물 {len(outputs)} (결과 기다림 {sum(1 for d in outputs if not d.get('result'))})\n"
             f"한 번도 쓰이지 않은 노트 {len(unused)}" + (": " + ", ".join(unused[:10]) if unused else ""))
    return errors, warns, stats


# ---------------------------------------------------------------- 밖에서 묻는 문

class Gate:
    """밖에 보이는 범위. 비공개 원천과 me/는 어떤 설정으로도 나가지 않는다."""

    def __init__(self, root: Path, expose=(), capture=False):
        self.root, self.capture = root, capture
        self.tiers = tuple(t for t in TIERS if t in OUTSIDE or t in expose)

    def docs(self, tiers=None):
        chosen = [t for t in (tiers or self.tiers) if t in self.tiers]
        return load(self.root, chosen or self.tiers, confidential=False)

    def tools(self):
        # readOnlyHint가 있어야 Codex 같은 클라이언트가 사람 없이 돌 때도 이 도구를 부른다
        tools = [{
            "name": "kb_search", "annotations": {"readOnlyHint": True},
            "description": "지식 베이스에서 찾는다 (search the knowledge base). 뜻이 같은 말을 여러 개 넣어도 "
                           "되고 하나만 맞아도 걸린다. " + GUIDE,
            "inputSchema": {"type": "object", "required": ["query"], "properties": {
                "query": {"type": "string", "description": "찾을 말. 띄어 쓴 낱말 여러 개"},
                "domain": {"type": "string", "description": "분야 이름 하나 (선택)"},
                "tiers": {"type": "array", "items": {"type": "string", "enum": list(self.tiers)},
                          "description": "볼 층 (선택). 비우면 전부"},
                "limit": {"type": "integer", "description": "돌려줄 건수. 기본 8"}}},
        }, {
            "name": "kb_get", "annotations": {"readOnlyHint": True},
            "description": "kb_search가 돌려준 id의 쪽 하나를 마크다운으로 읽는다 (read one page by id).",
            "inputSchema": {"type": "object", "required": ["id"], "properties": {
                "id": {"type": "string", "description": "kb_search 결과의 id"},
                "max_lines": {"type": "integer", "description": "앞에서 몇 줄만 읽을지 (선택)"}}},
        }]
        if self.capture:
            tools.append({
                "name": "kb_capture", "annotations": {"readOnlyHint": False, "destructiveHint": False},
                "description": "글 하나를 inbox에 떨어뜨린다 (drop a text into the inbox). 지식 베이스를 직접 "
                               "고치지 않는다. 다음 정리 때 원천으로 들어간다.",
                "inputSchema": {"type": "object", "required": ["title", "text"], "properties": {
                    "title": {"type": "string"}, "text": {"type": "string"},
                    "source": {"type": "string", "description": "보낸 시스템 이름"},
                    "confidential": {"type": "boolean", "description": "기본 true(inbox/confidential/에 둔다). "
                                     "남의 비공개 내용이 없는 글일 때만 false(inbox/에 둔다)"}}},
            })
        return tools

    def call(self, name: str, args: dict) -> str:
        if name == "kb_search":
            results = search(self.docs(args.get("tiers")), str(args.get("query", "")),
                             str(args.get("domain") or ""), int(args.get("limit") or 8))
            return show(results)
        if name == "kb_get":
            doc = find(self.docs(), str(args.get("id", "")))
            if not doc:
                raise ValueError("그런 id가 없거나 밖에 보이지 않는 쪽이다")
            return read(doc, int(args.get("max_lines") or 0))
        if name == "kb_capture" and self.capture:
            return capture(self.root, str(args.get("title", "")), str(args.get("text", "")),
                           str(args.get("source") or ""), args.get("confidential", True) is not False)
        raise ValueError(f"없는 도구: {name}")


def capture(root: Path, title: str, text: str, source: str, confidential: bool) -> str:
    if not text.strip():
        raise ValueError("text가 비어 있다")
    title, source = (re.sub(r"\s+", " ", x).strip() for x in (title, source))  # 머리말은 한 줄씩만
    now = datetime.datetime.now()
    safe = re.sub(r"[^0-9a-z가-힣]+", "-", title.lower()).strip("-")[:40] or "capture"
    folder = root / "inbox" / ("confidential" if confidential else "")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{now:%Y-%m-%d-%H%M%S}-{safe}.md"
    head = f"---\nfrom: {source or 'unknown'}\ncaptured: {now:%Y-%m-%d}\n---\n\n# {title.strip() or safe}\n\n"
    with open(path, "x", encoding="utf-8") as f:
        f.write(head + text.rstrip() + "\n")
    return f"{path.relative_to(root).as_posix()}에 두었다"


def rpc(gate: Gate, req: dict):
    """JSON-RPC 요청 하나를 처리한다. 알림이면 None."""
    rid, method = req.get("id"), req.get("method", "")
    params = req.get("params")
    if not isinstance(params, dict):
        params = {}

    def ok(result):
        return {"jsonrpc": "2.0", "id": rid, "result": result}

    if method == "initialize":
        asked = params.get("protocolVersion")
        return ok({"protocolVersion": asked if asked in PROTOCOLS else PROTOCOLS[0],
                   "capabilities": {"tools": {}},
                   "serverInfo": {"name": "kb", "version": VERSION},
                   "instructions": "읽기 전용 지식 베이스. kb_search로 찾고 kb_get으로 읽는다. " + GUIDE})
    if rid is None:
        return None
    if method == "ping":
        return ok({})
    if method == "tools/list":
        return ok({"tools": gate.tools()})
    if method == "tools/call":
        try:
            text = gate.call(str(params.get("name", "")), params.get("arguments") or {})
            return ok({"content": [{"type": "text", "text": text}], "isError": False})
        except Exception as exc:  # 도구 안의 오류는 결과로 돌려준다
            return ok({"content": [{"type": "text", "text": f"오류: {exc}"}], "isError": True})
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def run_stdio(gate: Gate):
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except ValueError:
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
        else:
            batch = req if isinstance(req, list) else [req]
            replies = [r for r in (rpc(gate, x) for x in batch if isinstance(x, dict)) if r]
            reply = replies if isinstance(req, list) else (replies[0] if replies else None)
        if reply:
            sys.stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
            sys.stdout.flush()


def run_http(gate: Gate, host: str, port: int):
    token = os.environ.get("KB_TOKEN", "")
    local = host in ("127.0.0.1", "localhost", "::1")
    if not local and not token:
        sys.exit("이 기기 밖에서 닿는 주소로 열려면 KB_TOKEN 환경변수로 토큰을 정해야 한다.")
    allowed = {o.strip() for o in os.environ.get("KB_ALLOWED_ORIGINS", "").split(",") if o.strip()}
    here = ("localhost", "127.0.0.1", "::1")

    class Handler(BaseHTTPRequestHandler):
        server_version = "kb/" + VERSION
        timeout = 30  # 말없이 붙어만 있는 연결을 끊는다

        def log_message(self, *args):
            pass

        def listed(self) -> str:
            """KB_ALLOWED_ORIGINS에 적힌 출처에서 온 요청이면 그 출처."""
            origin = self.headers.get("Origin") or ""
            return origin if origin and (origin in allowed or "*" in allowed) else ""

        def send(self, code: int, payload=None, extra=()):
            data = b"" if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            if data:
                self.send_header("Content-Type", "application/json; charset=utf-8")
            if self.listed():  # 적어 둔 출처의 브라우저만 답을 읽을 수 있다
                self.send_header("Access-Control-Allow-Origin", self.listed())
                self.send_header("Vary", "Origin")
            for name, value in extra:
                self.send_header(name, value)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def permit(self, auth=True) -> bool:
            if local and not token:
                # 토큰 없이 이 기기 안에서만 열었을 때는 다른 이름으로 들어온 요청을 받지 않는다.
                # 웹 페이지가 자기 주소를 127.0.0.1로 돌려 읽어 가는 것(DNS 리바인딩)을 막는다.
                try:
                    name = urlparse("//" + (self.headers.get("Host") or "")).hostname or ""
                except ValueError:
                    name = ""
                if name not in here:
                    self.send(403, {"error": "host not allowed"})
                    return False
            origin = self.headers.get("Origin")
            if origin and not self.listed():
                if (urlparse(origin).hostname or "") not in here:
                    self.send(403, {"error": "origin not allowed"})
                    return False
            if token and auth:
                given = self.headers.get("Authorization", "")
                if not hmac.compare_digest(given.encode(), f"Bearer {token}".encode()):
                    self.send(401, {"error": "unauthorized"})
                    return False
            return True

        def do_GET(self):
            if not self.permit():
                return
            url = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(url.query).items()}
            try:
                if url.path == "/health":
                    return self.send(200, {"ok": True, "version": VERSION, "tiers": list(gate.tiers)})
                if url.path in ("/search", "/query"):
                    tiers = [t for t in q.get("tier", "").split(",") if t] or None
                    results = search(gate.docs(tiers), q.get("q", ""), q.get("domain", ""), int(q.get("limit") or 8))
                    return self.send(200, {"results": results, "guide": GUIDE})
                if url.path == "/get":
                    doc = find(gate.docs(), q.get("id", ""))
                    if not doc:
                        return self.send(404, {"error": "not found"})
                    return self.send(200, {**entry(doc), "text": doc.path.read_text(encoding="utf-8", errors="replace")})
                if url.path == "/mcp":
                    return self.send(405, {"error": "POST only"})
                return self.send(404, {"error": "not found"})
            except Exception as exc:
                return self.send(400, {"error": str(exc)})

        def do_OPTIONS(self):
            """브라우저가 본 요청 앞에 보내는 확인. 적어 둔 출처에만 답한다. 토큰은 본 요청에서 본다."""
            if not self.permit(auth=False):
                return
            if not self.listed():
                return self.send(403, {"error": "origin not allowed"})
            self.send(204, extra=(("Access-Control-Allow-Methods", "GET, POST, OPTIONS"),
                                  ("Access-Control-Allow-Headers", "Authorization, Content-Type, Accept, "
                                   "Mcp-Session-Id, Mcp-Protocol-Version"),
                                  ("Access-Control-Max-Age", "600")))

        def do_POST(self):
            if not self.permit():
                return
            if urlparse(self.path).path != "/mcp":
                return self.send(404, {"error": "not found"})
            try:
                size = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                size = -1
            if not 0 <= size <= MAX_BODY:
                return self.send(413, {"error": f"body must be 0..{MAX_BODY} bytes"})
            try:
                req = json.loads(self.rfile.read(size) or b"null")
            except OSError:  # 적어 보낸 길이만큼 오지 않았다
                return
            except ValueError:
                return self.send(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})
            batch = req if isinstance(req, list) else [req]
            replies = [r for r in (rpc(gate, x) for x in batch if isinstance(x, dict)) if r]
            if not replies:
                return self.send(202)
            return self.send(200, replies if isinstance(req, list) else replies[0])

    server = ThreadingHTTPServer((host, port), Handler)
    print(f"kb serve: http://{host}:{port}  (/search?q=…, /get?id=…, POST /mcp)  층: {', '.join(gate.tiers)}"
          + ("  토큰 필요" if token else ""), file=sys.stderr)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


# ---------------------------------------------------------------- 명령줄

def main(argv=None) -> int:
    for stream in (sys.stdin, sys.stdout, sys.stderr):  # Windows 콘솔의 기본 인코딩(cp949 등)에 기대지 않는다
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="kb.py", description="찾기, 읽기, 색인, 점검, MCP")
    ap.add_argument("--root", default=os.environ.get("KB_ROOT") or str(Path(__file__).resolve().parent),
                    help="지식 베이스 폴더 (기본: 이 파일이 있는 곳)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("search", help="찾기")
    p.add_argument("query", nargs="+")
    p.add_argument("--tier", default="", help="볼 층. 쉼표로 여러 개: notes,wiki,sources,outputs")
    p.add_argument("--domain", default="")
    p.add_argument("--limit", type=int, default=8)
    p.add_argument("--json", action="store_true")
    p.add_argument("--confidential", action="store_true", help="비공개 원천도 본다 (이 기기 안에서만)")
    p = sub.add_parser("get", help="한 쪽 읽기")
    p.add_argument("id")
    p.add_argument("--max-lines", type=int, default=0)
    p.add_argument("--confidential", action="store_true")
    p = sub.add_parser("file", help="inbox의 원문을 sources/…/raw/로 옮기기. 빈 파일은 지운다")
    p.add_argument("path", help="inbox 안의 파일")
    p.add_argument("--name", default="", help="새 이름. 예: 2026-12-03-creator-c-long-video-intro. 빈 파일을 지울 때는 없어도 된다")
    p.add_argument("--whose", default="external", choices=("mine", "external", "confidential"))
    sub.add_parser("index", help="index.md 다시 쓰기")
    sub.add_parser("check", help="어긋난 곳 점검")
    for name, text in (("mcp", "MCP 서버 (stdio)"), ("serve", "HTTP 서버")):
        p = sub.add_parser(name, help=text)
        p.add_argument("--expose", default="", help="노트와 위키 말고 더 보일 층: sources,outputs")
        p.add_argument("--capture", action="store_true", help="inbox에 떨어뜨리는 도구를 켠다")
        if name == "serve":
            p.add_argument("--host", default="127.0.0.1")
            p.add_argument("--port", type=int, default=8765)
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()

    if args.cmd == "search":
        tiers = tuple(t for t in args.tier.split(",") if t in TIERS) or TIERS
        results = search(load(root, tiers, args.confidential), " ".join(args.query), args.domain, args.limit)
        print(json.dumps(results, ensure_ascii=False, indent=2) if args.json else show(results))
        return 0
    if args.cmd == "get":
        doc = find(load(root, confidential=args.confidential), args.id)
        if not doc:
            print(f"없음: {args.id}", file=sys.stderr)
            return 1
        print(read(doc, args.max_lines))
        return 0
    if args.cmd == "file":
        try:
            print(file_raw(root, args.path, args.name, args.whose))
        except ValueError as exc:
            print(f"오류: {exc}", file=sys.stderr)
            return 1
        return 0
    if args.cmd == "index":
        print(write_index(root))
        return 0
    if args.cmd == "check":
        errors, warns, stats = check(root)
        for line in errors:
            print("오류  " + line)
        for line in warns:
            print("주의  " + line)
        print(stats)
        print(f"오류 {len(errors)}, 주의 {len(warns)}")
        return 1 if errors else 0
    gate = Gate(root, tuple(t for t in args.expose.split(",") if t in TIERS), args.capture)
    if args.cmd == "mcp":
        run_stdio(gate)
    else:
        run_http(gate, args.host, args.port)
    return 0


if __name__ == "__main__":
    sys.exit(main())
