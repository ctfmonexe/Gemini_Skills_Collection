#!/usr/bin/env python3
"""
md_to_spider.py — Zero-dependency Markdown-to-Interactive-Spiderweb HTML generator
for the `spidermap` skill (Glacier Glass aesthetic).

Usage:
    python3 scripts/md_to_spider.py input.md output.html [--template path] [--strict]
"""

from __future__ import annotations

import argparse
import html as html_lib
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit


RING_RULES = [
    ("inner", ("内圈", "必知底座", "底座", "核心底座", "inner")),
    ("middle", ("中圈", "实战生态", "实战", "生态", "middle")),
    ("outer", ("外圈", "前沿", "易混", "延伸", "outer")),
]

HEAT_TAGS = {"经典底座", "常用术语", "近期热词", "前沿探索", "核心经典", "前沿热点"}


def normalize_name(name: str) -> str:
    """Preserve meaningful punctuation and case in terminology."""
    return " ".join(name.split())


def detect_ring(heading_text: str) -> str:
    lower = heading_text.lower()
    for ring_key, keywords in RING_RULES:
        if any(k in lower for k in keywords):
            return ring_key
    return "middle"


def parse_meta_line(line: str) -> dict[str, str]:
    meta: dict[str, str] = {}
    body = line.lstrip(">").strip()
    for part in body.split("|"):
        part = part.strip()
        if "：" in part:
            k, v = part.split("：", 1)
            meta[k.strip()] = v.strip()
        elif ":" in part:
            k, v = part.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta


def parse_concept_header(raw_line: str) -> dict[str, Any]:
    """
    Parse a line like:
      - **工具调用（Function Calling）** `经典底座` `[前置依赖]` `[黄金搭档]` [1][2]
    """
    text = re.sub(r"^\s*[-*]\s+", "", raw_line).strip()

    # Extract bold title
    title_match = re.match(r"\*\*(.+?)\*\*(.*)", text)
    if title_match:
        full_title = title_match.group(1).strip()
        rest = title_match.group(2).strip()
    else:
        full_title = text.split("`", 1)[0].strip()
        rest = text[len(full_title) :].strip()

    # Split Chinese main name & optional English/alias subtitle in parentheses
    sub_match = re.match(r"^(.+?)[（(]([^）)]+)[）)]$", full_title)
    if sub_match:
        name = sub_match.group(1).strip()
        subtitle = sub_match.group(2).strip()
    else:
        name = full_title
        subtitle = ""

    # Extract inline code tags
    code_tags = re.findall(r"`([^`]+)`", rest)
    heat = ""
    relations: list[str] = []
    for tag in code_tags:
        t = tag.strip()
        if t in HEAT_TAGS:
            heat = t
        elif t.startswith("[") and t.endswith("]"):
            relations.append(t[1:-1].strip())
        else:
            relations.append(t)

    # Extract citation numbers outside backticks
    rest_no_code = re.sub(r"`[^`]+`", "", rest)
    citations = [int(n) for n in re.findall(r"\[(\d+)\]", rest_no_code)]

    return {
        "fullTitle": full_title,
        "name": name,
        "subtitle": subtitle,
        "heat": heat,
        "relationTags": relations,
        "citations": citations,
    }


def parse_sources(lines: list[str]) -> list[dict[str, Any]]:
    sources: list[dict[str, Any]] = []
    for line in lines:
        m = re.match(r"^\s*(\d+)\.\s+(.+)$", line.strip())
        if not m:
            continue
        num = int(m.group(1))
        body = m.group(2).strip()

        # Allow balanced ASCII parentheses inside URLs. Full-width parentheses
        # introduce the date/locator in older spidermap source lists.
        url = ""
        md_link = re.match(r"\[([^\]]+)\]\((https?://[^\s（）<>]+)\)", body, re.I)
        if md_link:
            title = md_link.group(1).strip()
            url = md_link.group(2).strip()
            meta = body[md_link.end():].strip(" —-–|")
        else:
            url_match = re.search(r"https?://[^\s（）<>》]+", body, re.I)
            if url_match:
                url = url_match.group(0).rstrip(".,;，。；")
            if url:
                parts = body.split(url, 1)
                title = parts[0].strip(" —-–|：:<")
                meta = parts[1].strip(" —-–|>")
            else:
                title = body
                meta = ""

        if meta.startswith("（") and meta.endswith("）"):
            meta = meta[1:-1]
        if not title:
            title = url or f"参考来源 {num}"

        sources.append(
            {
                "id": num,
                "title": title,
                "url": url,
                "meta": meta,
            }
        )
    return sources


def parse_markdown(md_text: str) -> dict[str, Any]:
    lines = md_text.splitlines()
    title = "蛛网广度知识图谱"
    center_label = "中心主题"
    meta: dict[str, str] = {}
    overview_lines: list[str] = []

    sectors: list[dict[str, Any]] = []
    nodes: list[dict[str, Any]] = []
    explicit_edges: list[dict[str, str]] = []
    source_lines: list[str] = []
    issues: list[str] = []

    section_mode = "preamble"
    current_sector: dict[str, Any] | None = None
    current_ring = "inner"
    current_node: dict[str, Any] | None = None

    for raw_line in lines:
        line = raw_line.rstrip()
        stripped = line.strip()

        # H1 Title
        if stripped.startswith("# ") and not stripped.startswith("## "):
            title = stripped[2:].strip()
            center_label = re.sub(r"\s*[·|｜—-]\s*蛛网广度(?:知识)?图谱$", "", title).strip() or title
            continue

        # Top metadata blockquote right under H1
        if section_mode == "preamble" and stripped.startswith(">"):
            meta.update(parse_meta_line(stripped))
            continue

        # H2 major sections
        if stripped.startswith("## "):
            h2 = stripped[3:].strip()
            if any(k in h2 for k in ("中心锚点", "知识版图", "概览", "概述")):
                section_mode = "overview"
            elif any(k in h2 for k in ("蛛网概念", "概念图谱", "概念全景", "图谱")):
                section_mode = "concepts"
            elif any(k in h2 for k in ("跨区", "强连接", "关联连线", "跨扇区")):
                section_mode = "links"
            elif any(k in h2 for k in ("信息来源", "参考来源", "参考文献", "来源")):
                section_mode = "sources"
            else:
                section_mode = "other"
            current_node = None
            continue

        if section_mode == "overview":
            if stripped:
                overview_lines.append(stripped)
            continue

        if section_mode == "sources":
            if stripped:
                source_lines.append(stripped)
            continue

        if section_mode == "links":
            if stripped.startswith(("-", "*")):
                body = re.sub(r"^\s*[-*]\s+", "", stripped)
                # Pattern: **A** -> **B**｜关系：X｜说明：Y
                m = re.match(
                    r"\*\*(.+?)\*\*\s*(?:->|→|—>|↔)\s*\*\*(.+?)\*\*(.*)", body
                )
                if m:
                    src_name = m.group(1).strip()
                    dst_name = m.group(2).strip()
                    tail = m.group(3).strip()
                    rel_label = "跨区关联"
                    desc = ""
                    for seg in re.split(r"[｜|]", tail):
                        seg = seg.strip()
                        if not seg:
                            continue
                        if seg.startswith(("关系：", "关系:", "关系标签：", "关系标签:")):
                            rel_label = re.split(r"[：:]", seg, 1)[1].strip()
                        elif seg.startswith(("说明：", "说明:")):
                            desc = re.split(r"[：:]", seg, 1)[1].strip()
                    explicit_edges.append(
                        {
                            "sourceName": src_name,
                            "targetName": dst_name,
                            "relation": rel_label,
                            "desc": desc,
                        }
                    )
                else:
                    issues.append(f"无法解析跨区关系：{stripped}")
            continue

        if section_mode == "concepts":
            # H3 Sector header
            if stripped.startswith("### "):
                sec_raw = stripped[4:].strip()
                # Strip leading "扇区 1：" or "1. "
                sec_clean = re.sub(r"^(?:扇区\s*\d+\s*[：:.、]?|\d+\s*[.、：:])\s*", "", sec_raw)
                sub_m = re.match(r"^(.+?)[（(]([^）)]+)[）)]$", sec_clean)
                if sub_m:
                    sec_name = sub_m.group(1).strip()
                    sec_sub = sub_m.group(2).strip()
                else:
                    sec_name = sec_clean
                    sec_sub = ""
                current_sector = {
                    "id": f"s{len(sectors) + 1}",
                    "index": len(sectors),
                    "name": sec_name,
                    "subtitle": sec_sub,
                    "tagline": "",
                }
                sectors.append(current_sector)
                current_node = None
                continue

            # Sector tagline blockquote
            if current_sector and stripped.startswith(">") and current_node is None:
                tag_text = stripped.lstrip(">").strip()
                tag_text = re.sub(r"^(?:经线定位|扇区定位|定位)\s*[：:]\s*", "", tag_text)
                current_sector["tagline"] = tag_text
                continue

            # H4 Ring header
            if stripped.startswith("#### "):
                current_ring = detect_ring(stripped[5:].strip())
                current_node = None
                continue

            # Top-level concept bullet: "- **Concept**"
            if re.match(r"^[-*]\s+\*\*", raw_line):
                if current_sector is None:
                    current_sector = {
                        "id": "s1",
                        "index": 0,
                        "name": "核心维度",
                        "subtitle": "",
                        "tagline": "",
                    }
                    sectors.append(current_sector)
                parsed = parse_concept_header(raw_line)
                node_id = f"n{len(nodes) + 1}"
                current_node = {
                    "id": node_id,
                    "sectorId": current_sector["id"],
                    "sectorIndex": current_sector["index"],
                    "sectorName": current_sector["name"],
                    "ring": current_ring,
                    "name": parsed["name"],
                    "subtitle": parsed["subtitle"],
                    "fullTitle": parsed["fullTitle"],
                    "heat": parsed["heat"] or "未标注",
                    "relationTags": parsed["relationTags"],
                    "citations": parsed["citations"],
                    "definition": "",
                    "usage": "",
                    "relatedRaw": [],
                }
                nodes.append(current_node)
                continue

            # Nested detail bullets under current concept
            if current_node and re.match(r"^\s+[-*]\s+", raw_line):
                sub_text = re.sub(r"^\s+[-*]\s+", "", raw_line).strip()
                m_field = re.match(r"^\*\*([^*]+)\*\*\s*[：:]\s*(.+)$", sub_text)
                if not m_field:
                    m_field = re.match(r"^([^：:]{2,6})\s*[：:]\s*(.+)$", sub_text)
                if m_field:
                    key = m_field.group(1).strip()
                    val = m_field.group(2).strip()
                    # Also capture trailing citations inside field text
                    for c_num in re.findall(r"\[(\d+)\]", val):
                        num_i = int(c_num)
                        if num_i not in current_node["citations"]:
                            current_node["citations"].append(num_i)
                    if any(k in key for k in ("定义", "说明", "解释")):
                        current_node["definition"] = val
                    elif any(k in key for k in ("用途", "场景", "应用", "价值")):
                        current_node["usage"] = val
                    elif any(k in key for k in ("关联", "相关", "连接")):
                        items = [
                            x.strip(" `[]")
                            for x in re.split(r"[,，、;；]+", val)
                            if x.strip(" `[]")
                        ]
                        current_node["relatedRaw"].extend(items)
                continue

    # Build lookup map from concept name / subtitle to node id
    lookup: dict[str, set[str]] = {}
    primary: set[str] = set()
    for n in nodes:
        key = normalize_name(n["name"])
        if key in primary:
            issues.append(f"重复概念名：{key}")
        primary.add(key)
        for alias in (n["name"], n["fullTitle"], n["subtitle"]):
            if alias:
                lookup.setdefault(normalize_name(alias), set()).add(n["id"])

    def resolve_node_id(raw_name: str) -> str | None:
        key = normalize_name(raw_name)
        matches = lookup.get(key, set())
        if len(matches) == 1:
            return next(iter(matches))
        issues.append(f"关联目标不存在或有歧义：{raw_name}")
        return None

    edges: list[dict[str, Any]] = []
    seen_pairs: set[tuple[str, str]] = set()

    # 1. Explicit cross-sector strong edges first
    for e in explicit_edges:
        s_id = resolve_node_id(e["sourceName"])
        t_id = resolve_node_id(e["targetName"])
        if s_id and s_id == t_id:
            issues.append(f"不能关联自身：{e['sourceName']}")
        if not e["desc"]:
            issues.append(f"缺少跨区关系说明：{e['sourceName']} → {e['targetName']}")
        if s_id and t_id and s_id != t_id:
            pair = (min(s_id, t_id), max(s_id, t_id))
            if pair not in seen_pairs:
                seen_pairs.add(pair)
                edges.append(
                    {
                        "source": s_id,
                        "target": t_id,
                        "relation": e["relation"],
                        "desc": e["desc"],
                        "strong": True,
                    }
                )

    # 2. Implicit edges from each node's "关联" field
    for n in nodes:
        for rel_name in n["relatedRaw"]:
            t_id = resolve_node_id(rel_name)
            if t_id == n["id"]:
                issues.append(f"不能关联自身：{n['name']}")
            if t_id and t_id != n["id"]:
                pair = (min(n["id"], t_id), max(n["id"], t_id))
                if pair not in seen_pairs:
                    seen_pairs.add(pair)
                    rel_tag = n["relationTags"][0] if len(n["relationTags"]) == 1 else "概念关联"
                    edges.append(
                        {
                            "source": n["id"],
                            "target": t_id,
                            "relation": rel_tag,
                            "desc": "",
                            "strong": False,
                        }
                    )

    sources = parse_sources(source_lines)
    source_ids = {s["id"] for s in sources}
    for content in overview_lines + [edge["desc"] for edge in explicit_edges]:
        for ref in re.findall(r"\[(\d+)\]", content):
            if int(ref) not in source_ids:
                issues.append(f"概览或跨区说明引用了不存在的来源 [{ref}]")

    # Build summary stats
    ring_counts = {"inner": 0, "middle": 0, "outer": 0}
    for n in nodes:
        ring_counts[n["ring"]] = ring_counts.get(n["ring"], 0) + 1

    return {
        "title": title,
        "centerLabel": center_label,
        "meta": meta,
        "overview": "\n".join(overview_lines),
        "issues": issues,
        "sectors": sectors,
        "nodes": nodes,
        "edges": edges,
        "sources": sources,
        "stats": {
            "total": len(nodes),
            "sectors": len(sectors),
            "edges": len(edges),
            "sources": len(sources),
            "rings": ring_counts,
        },
    }


def validate(data: dict[str, Any]) -> list[str]:
    """Check structure offline. This cannot verify claims or visit a source."""
    errors = data["issues"].copy()
    if not data["nodes"]:
        errors.append("未解析到概念卡片")
    for label, key in (("概念总数", "total"), ("覆盖扇区", "sectors"), ("参考来源", "sources")):
        declared = data["meta"].get(label)
        if declared is None:
            continue
        count = re.fullmatch(r"(\d+)\s*[个条]?", declared)
        actual = data["stats"][key]
        if not count or int(count.group(1)) != actual:
            errors.append(f"{label}声明为 {declared}，实际为 {actual}")

    ids = set()
    for source in data["sources"]:
        num = source["id"]
        if num in ids or num < 1:
            errors.append(f"无效或重复的来源编号：[{num}]")
        ids.add(num)
        try:
            url = urlsplit(source["url"])
            if url.scheme not in ("http", "https") or not url.hostname:
                raise ValueError
        except ValueError:
            errors.append(f"来源 [{num}] 缺少有效的 HTTP(S) 地址")

    linked_ids = {e[k] for e in data["edges"] for k in ("source", "target")}
    for node in data["nodes"]:
        name = node["name"]
        if len(data["nodes"]) > 1 and node["id"] not in linked_ids:
            errors.append(f"{name} 没有有效关联")
        for field, label in (("definition", "定义"), ("usage", "用途"), ("citations", "出处编号")):
            if not node[field]:
                errors.append(f"{name} 缺少{label}")
        for cite in set(node["citations"]) - ids:
            errors.append(f"{name} 引用了不存在的来源 [{cite}]")
    return errors


def render_html(data: dict[str, Any], template_path: Path) -> str:
    template_html = template_path.read_text(encoding="utf-8")
    placeholder = "/*__SPIDER_DATA_PLACEHOLDER__*/"
    if template_html.count(placeholder) != 1:
        raise ValueError(f"Expected exactly one data placeholder: {template_path}")

    safe_json = json.dumps(data, ensure_ascii=False, indent=2)
    # Prevent premature </script> closing inside injected JSON
    safe_json = safe_json.replace("<", "\\u003c")
    title = html_lib.escape(data["title"])
    return template_html.replace("__SPIDER_PAGE_TITLE__", title).replace(placeholder, safe_json)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Convert spidermap Markdown into a Glacier Glass interactive HTML spiderweb."
    )
    parser.add_argument("input_md", help="Path to the structured spidermap Markdown file")
    parser.add_argument("output_html", help="Path to write the standalone interactive HTML file")
    parser.add_argument(
        "--template",
        default=None,
        help="Optional path to spider_template.html (defaults to ../templates/spider_template.html)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Reject inconsistent counts, invalid references and incomplete cards before writing HTML",
    )
    args = parser.parse_args()

    in_path = Path(args.input_md).resolve()
    out_path = Path(args.output_html).resolve()

    if not in_path.exists():
        print(f"[ERROR] Input Markdown not found: {in_path}", file=sys.stderr)
        return 1

    if args.template:
        tpl_path = Path(args.template).resolve()
    else:
        tpl_path = Path(__file__).resolve().parent.parent / "templates" / "spider_template.html"

    if not tpl_path.exists():
        print(f"[ERROR] HTML template not found: {tpl_path}", file=sys.stderr)
        return 1

    if out_path in (in_path, tpl_path):
        print("[ERROR] Output would overwrite the input or template.", file=sys.stderr)
        return 1
    md_text = in_path.read_text(encoding="utf-8-sig")
    data = parse_markdown(md_text)

    errors = validate(data)
    for error in errors:
        level = "ERROR" if args.strict else "WARN"
        print(f"[{level}] {error}", file=sys.stderr)
    if errors and args.strict:
        return 2

    html = render_html(data, tpl_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")

    st = data["stats"]
    print(
        f"[OK] Generated {out_path.name} — {st['total']} concepts "
        f"(inner:{st['rings']['inner']}, middle:{st['rings']['middle']}, outer:{st['rings']['outer']}), "
        f"{st['sectors']} sectors, {st['edges']} links, {st['sources']} sources."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
