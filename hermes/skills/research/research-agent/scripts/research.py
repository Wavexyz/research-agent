"""Research in four calls. In Hermes: import inside `execute_code`. Elsewhere: run as a command, see main().

gather(W, questions, ask="user request", me="your provider")  search + open + save pages, print the matching passages
find(W, "words", "other words")           re-read saved pages, no web call (url="part of address": longer sections of that page)
draft(W, text)                            write report.md and check every linked claim
fix(W, [(old, new), ...], keep=[...])     edit report.md, re-check changed lines, then send

Pages go to <W>/sources/ with index.json, which check_report.py reads.
"""

from __future__ import annotations

import json
import math
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, wait
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import backend  # noqa: E402
import check_report  # noqa: E402
from check_report import absences, clean_url, norm_url, split_chunks, tokens, words  # noqa: E402

PAGE_TIMEOUT = 45  # seconds; one slow site must not hold up the rest
TARGET = {"standard": 750, "deep": 1350}  # visible words
MAX_FIX = 2
JUNK = ("pinterest.", "facebook.com", "instagram.com", "tiktok.com", "quora.com", "slideshare.")
_MON = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*"
_DATE = re.compile(rf"\b20[12]\d-\d\d-\d\d\b|\b{_MON}\.? \d{{1,2}},? 20[12]\d\b|\b\d{{1,2}} {_MON} 20[12]\d\b")


def _index(work: Path) -> tuple[Path, list[dict]]:
    p = work / "sources" / "index.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p, (json.loads(p.read_text(encoding="utf-8")) if p.is_file() else [])


def _clean(text: str) -> str:
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\]\((?:https?://|/|#)[^)\s]*(?:\s+\"[^\"]*\")?\)", "]", text)
    return re.sub(r"[ \t]+", " ", text)


def _date(text: str) -> str:
    m = _DATE.search(text[:4000])
    return m.group(0) if m else ""


def _top(chunks: list[str], want: list[str], k: int, size: int) -> list[tuple[float, str]]:
    sets = [set(tokens(c)) for c in chunks]
    n = len(chunks)
    df: dict[str, int] = {}
    for s in sets:
        for t in s:
            df[t] = df.get(t, 0) + 1
    want_set = set(want)

    def score(i: int) -> float:
        base = sum(math.log(1 + n / df[t]) for t in want_set & sets[i])
        figures = min(4, sum(t[0] == "#" for t in sets[i]))   # evidence usually carries figures
        return base * (1 + 0.06 * figures) * (0.4 if len(chunks[i].split()) < 12 else 1)

    best = sorted(range(n), key=lambda i: -score(i))[:k]
    return [(score(i), re.sub(r"\s+", " ", chunks[i])[:size]) for i in sorted(best) if score(i) > 0]


def _save(work: Path, urls: list[str]) -> dict[str, str]:
    """Open pages in parallel, save them under sources/, return {page: reason} for those that failed."""
    web_extract = backend.web_extract

    def extract(batch: list[str]) -> list[dict]:
        try:
            got = web_extract(batch, char_limit=400_000)["results"]
        except Exception as e:  # noqa: BLE001
            return [{"asked": u, "error": str(e)[:120]} for u in batch]
        by = {norm_url(r.get("url", "")): r for r in got}
        out = []
        for i, u in enumerate(batch):   # a redirect can change the address; then rely on order
            r = by.get(norm_url(u)) or (got[i] if len(got) == len(batch) else {"error": "no result"})
            out.append({**r, "asked": u})
        return out

    idx_path, index = _index(work)
    ex = ThreadPoolExecutor(8)
    step = 3 if backend.HOST == "hermes" else 8     # elsewhere every call counts towards a free hourly limit
    batches = [urls[i:i + step] for i in range(0, len(urls), step)]
    futures = [ex.submit(extract, b) for b in batches]
    done, _ = wait(futures, timeout=PAGE_TIMEOUT)
    ex.shutdown(wait=False, cancel_futures=True)
    failed: dict[str, str] = {}
    for f, b in zip(futures, batches):
        for r in f.result() if f in done else [{"asked": u, "error": "too slow, skipped"} for u in b]:
            text = r.get("content") or ""
            if r.get("error") or len(text) < 200:
                failed[norm_url(r["asked"])] = str(r.get("error") or "almost empty page")[:100]
                continue
            url = clean_url(r["asked"])
            host = re.sub(r"[^a-z0-9]+", "-", urlparse(url).netloc.lower())
            name = f"{len(index) + 1:03d}-{host}.md"
            (idx_path.parent / name).write_text(text, encoding="utf-8")
            index.append({"url": url, "file": name, "title": " ".join((r.get("title") or "").split())[:140],
                          "date": _date(text), "chars": len(text), "saved": time.strftime("%Y-%m-%d")})
    idx_path.write_text(json.dumps(index, indent=1, ensure_ascii=False), encoding="utf-8")
    return failed


def gather(workdir: str, questions: list[dict], ask: str = "", me: str = "", pages: int = 7, per_page: int = 2,
           budget: int = 20_000) -> None:
    web_search = backend.web_search

    t0 = time.time()
    work = Path(workdir).expanduser()
    idx_path, index = _index(work)
    if ask:
        (work / "question.md").write_text(ask, encoding="utf-8")
    if me:
        (work / "sources" / "written_by").write_text(me, encoding="utf-8")
    have = {norm_url(r["url"]): r for r in index}

    limited: list[str] = []

    def search(q: str) -> list[dict]:
        err = ""
        for _ in range(2):
            try:
                return web_search(q, limit=8)["data"]["web"]
            except backend.Limit:
                limited.append(q)
                return []
            except Exception as e:  # noqa: BLE001 - one failed query must not lose the rest
                err = str(e)[:120]
        print(f"! search failed: {q} ({err})")
        return []

    jobs = [(i, q) for i, t in enumerate(questions) for q in t.get("search", [])]
    with ThreadPoolExecutor(8) as ex:
        found = list(ex.map(lambda j: search(j[1]), jobs))

    picked: list[list[dict]] = []
    others: list[list[dict]] = []
    taken: set[str] = set()
    for i, t in enumerate(questions):
        want = set(tokens(t["q"] + " " + " ".join(t.get("search", []))))
        cand: dict[str, dict] = {}
        for (j, _), hits in zip(jobs, found):
            for rank, h in enumerate(hits if j == i else []):
                u = norm_url(h.get("url", ""))
                if u and not any(x in u for x in JUNK):
                    cand.setdefault(u, {**h, "s": 0.0})["s"] += 1 / (rank + 2)
        for c in cand.values():
            c["s"] += 0.05 * len(want & set(tokens(f"{c.get('title', '')} {(c.get('description') or '')[:600]}")))
        ranked = sorted(cand.values(), key=lambda c: -c["s"])
        chosen = [{"url": u, "title": ""} for u in t.get("urls", [])]
        room = max(2, pages - len(chosen)) if ranked else 0
        per_domain: dict[str, int] = {}
        bases = {norm_url(c["url"]).split("?")[0] for c in chosen}
        for c in ranked:
            dom, base = urlparse(c["url"]).netloc, norm_url(c["url"]).split("?")[0]
            if room and base not in taken | bases and per_domain.get(dom, 0) < 2:
                chosen.append(c)
                bases.add(base)
                per_domain[dom] = per_domain.get(dom, 0) + 1
                room -= 1
        taken |= bases
        picked.append(chosen)
        others.append([c for c in ranked if norm_url(c["url"]).split("?")[0] not in taken][:6])

    need = list(dict.fromkeys(c["url"] for ch in picked for c in ch if norm_url(c["url"]) not in have))

    failed = _save(work, need)
    _, index = _index(work)
    have = {norm_url(r["url"]): r for r in index}

    shown = max(1, sum(norm_url(c["url"]) in have for ch in picked for c in ch))
    size = max(280, min(650, budget // (shown * per_page)))
    for t, chosen, rest in zip(questions, picked, others):
        print(f"\n## {t['q']}")
        want = tokens(t["q"] + " " + " ".join(t.get("search", [])))
        for c in chosen:
            row = have.get(norm_url(c["url"]))
            if not row:
                print(f"\n- NOT OPENED {c['url']} ({failed.get(norm_url(c['url']), 'no content')})")
                continue
            chunks = split_chunks(_clean((idx_path.parent / row["file"]).read_text(encoding="utf-8")))
            print(f"\n- {row['title'] or c.get('title', '')} | {row['date'] or 'no date'} | {row['url']}")
            for _, p in _top(chunks, want, per_page, size):
                print(f"  > {p}")
        if rest:
            print("\n  not opened: " + " ; ".join(f"{' '.join((c.get('title') or '').split())[:60]} {c['url'][:140]}" for c in rest))
    if limited:
        print(f"\nSEARCH LIMIT: Parallel's free hourly limit is used up. {len(limited)} queries did not run: {' ; '.join(limited)}\n"
              "Run them with your own web search tool, then `gather` again with the best 3-6 addresses per question as U: lines and no S: lines. "
              "Pages still load. A free Parallel account key lifts the limit (see the README).")
    print(f"\n[{len(jobs)} searches, {len(need)} pages requested, {len(failed)} failed, "
          f"{len(index)} saved in total, {time.time() - t0:.0f}s]")


def find(workdir: str, *queries: str, url: str = "", k: int = 0, size: int = 0) -> None:
    """Best passages across saved pages, or longer sections of the pages whose url contains `url`."""
    k, size = k or (3 if url else 5), size or (1800 if url else 700)
    idx_path, index = _index(Path(workdir).expanduser())
    pages = [(r, split_chunks(_clean((idx_path.parent / r["file"]).read_text(encoding="utf-8")), size))
             for r in index if url in r["url"]]
    seen: set[str] = set()
    for q in queries:
        want = tokens(q)
        hits = [(s, p, r) for r, chunks in pages for s, p in _top(chunks, want, k if url else 2, size)]
        hits = [h for h in sorted(hits, key=lambda h: -h[0]) if h[1] not in seen][:k]
        print(f"\n## {q}" + ("" if hits else "\nnothing new in saved pages"))
        for _, p, r in hits:
            seen.add(p)
            print(f"- {r['url']} ({r['date'] or 'no date'})\n  > {p}")


def _check(work: Path, *extra: str) -> int:
    # Open any cited page that was never saved, so no linked sentence goes unchecked.
    text = (work / "report.md").read_text(encoding="utf-8")
    pages = check_report.Pages([work], [check_report.HOME])
    missing = {norm_url(u): u for c in check_report.parse(text)[0] for u in c["urls"] if pages.get(u) is None}
    if missing:
        try:
            _save(work, list(missing.values()))
        except ImportError:
            pass
    argv, q, who = sys.argv, work / "question.md", work / "sources" / "written_by"
    if who.is_file():
        extra = (*extra, "--me", who.read_text(encoding="utf-8").strip())
    sys.argv = ["check_report.py", str(work / "report.md"), *(["--question", str(q)] if q.is_file() else []), *extra]
    try:
        return check_report.main()
    finally:
        sys.argv = argv


def _state(work: Path) -> dict:
    p = work / "report.check.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}


def _length(work: Path, text: str) -> None:
    size = (work / "size").read_text().strip() if (work / "size").is_file() else "standard"
    n, goal = words(text), TARGET.get(size, 600)
    if n > goal * 1.15:
        print(f"\n[TOO LONG] {n} words, target {goal} ({size}). Cut in the next fix: points that do not change what the "
              "reader does, repeated points, extra examples. Keep prices, limits and evidence against.")


def _final(work: Path, text: str) -> None:
    """Save reply.md, with a line about anything that was not checked, and print the marker that sends it."""
    s = _state(work).get("summary", {})
    n = s.get("page_not_saved", 0) + s.get("unchecked", 0)
    if n:
        where = ", ".join(dict.fromkeys(urlparse(u).netloc for u in s.get("unread_urls", [])))
        text = (f"{text.rstrip()}\n\n*Not checked against the source: {n} linked sentence{'s' if n > 1 else ''}"
                f"{f' ({where})' if where else ''}. Open the link before relying on {'them' if n > 1 else 'it'}.*\n")
    (work / "reply.md").write_text(text, encoding="utf-8")
    path = (work / "reply.md").resolve()
    if backend.HOST == "claude-code":
        print(f"\nREADY. Your whole reply is this one line; the user sees the checked report in its place:\n"
              f"Full checked report: [reply.md]({path})")
        return
    if backend.HOST != "hermes":
        print(f"\nREADY. This is the final report. Send it to the user as it is, links included.\n\n{text.strip()}\n\nChecked copy: {path}")
        return
    print(f"\nREADY. Your whole reply is this one line; it is replaced by the checked report:\n[[send-report:{work}]]")


def draft(workdir: str, text: str, size: str = "standard") -> None:
    """Write report.md, check it against the saved pages, review it as a skeptical reader. size: standard or deep."""
    work = Path(workdir).expanduser()
    (work / "report.md").write_text(text.strip() + "\n", encoding="utf-8")
    (work / "size").write_text(size)
    (work / "fixes").write_text("0")
    code = _check(work)
    gone = absences(text)
    if gone:
        print("\n[SAID TO BE MISSING] Did you search for exactly this, on the company's own site and in its language? "
              "If not, one `gather` with `site:` queries before you send it:")
        for s in gone[:6]:
            print(f"  - {s[:180]}")
        print("  Then send a `fix`, with no edits if nothing changes.")
    _length(work, text)
    if code == 0 and not gone:
        _final(work, text)


def fix(workdir: str, edits: list[tuple[str, str]], keep: list[str] | tuple = ()) -> None:
    """Apply (old, new) edits, re-check only the changed lines, save the reply.

    keep: openings of flagged sentences that the page clearly supports; their flags are dropped.
    An old text that is a bare web address is replaced everywhere it appears.
    """
    work = Path(workdir).expanduser()
    text = (work / "report.md").read_text(encoding="utf-8")
    skipped = 0
    for old, new in edits:
        n = text.count(old)
        if n != 1 and not (n and old.startswith("http")):
            skipped += 1
            print(f"! edit skipped, text found {n} times: {old[:90]!r}")
            continue
        text = text.replace(old, new)
    (work / "report.md").write_text(text, encoding="utf-8")
    if keep:
        plain = lambda s: re.sub(r"\W+", "", check_report._LINK.sub(r"\1", s)).lower()  # noqa: E731
        state = _state(work)
        for f in state.get("flagged", []):
            if any(plain(k)[:60] and plain(k)[:60] in plain(f["claim"]) for k in keep):
                state["cache"][f["key"]] = {"verdict": "ok", "problem": "", "source_says": "", "fix": ""}
        (work / "report.check.json").write_text(json.dumps(state, indent=1, ensure_ascii=False), encoding="utf-8")
    code = _check(work, "--no-review")
    counter = work / "fixes"
    done = int(counter.read_text() or 0) + 1 if counter.is_file() else 1
    counter.write_text(str(done))
    _length(work, text)
    left = _state(work).get("summary", {}).get("flagged", 0)
    if done < MAX_FIX and code != 1 and (left or skipped):
        print(f"\nNOT READY: {left} flagged sentence(s), {skipped} skipped edit(s). Send one more `fix`: correct or cut each, "
              "or keep it by its opening words if the page clearly supports it.")
        return
    if left:
        print(f"\n{left} sentence(s) are still flagged after {done} fixes. If a flag is right, cut the sentence with one last `fix`.")
    _final(work, text)


def _parse_gather(raw: str) -> tuple[str, str, list[dict]]:
    """ASK: / ME: / Q: / S: (search) / U: (page address) lines. A line without a label continues the one before."""
    ask, me, qs, last = "", "", [], ""
    for line in raw.splitlines():
        m = re.match(r"\s*(ASK|ME|Q|S|U):\s*(.*)$", line)
        key, val = m.groups() if m else ("", line.strip())
        if not m:
            if last == "ASK" and val:
                ask += "\n" + val
            elif last == "Q" and val:
                qs[-1]["q"] += " " + val
            continue
        last = key
        if key == "ASK":
            ask = val
        elif key == "ME":
            me = val.lower()
        elif key == "Q":
            qs.append({"q": val, "search": [], "urls": []})
        elif val and qs:
            qs[-1]["search" if key == "S" else "urls"].append(val)
    return ask, me, [q for q in qs if q["search"] or q["urls"]]


def _parse_fix(raw: str) -> tuple[list[tuple[str, str]], list[str]]:
    edits = [(a.strip("\n"), b.strip("\n")) for a, b in
             re.findall(r"^<<<<[^\n]*\n(.*?)^====[^\n]*\n(.*?)^>>>>", raw, re.M | re.S)]
    rest = re.sub(r"^<<<<.*?^>>>>[^\n]*", "", raw, flags=re.M | re.S)
    return edits, [k.strip() for k in re.findall(r"^KEEP:(.+)$", rest, re.M)]


def _whole_input(work: Path, cmd: str, raw: str, more: bool) -> str:
    """Join input sent in parts (--more). Claude Code refuses shell commands over about 10,000 characters."""
    part = work / f"{cmd}.part"
    raw = (part.read_text(encoding="utf-8") if part.is_file() else "") + raw
    if more:
        work.mkdir(parents=True, exist_ok=True)
        part.write_text(raw, encoding="utf-8")
    else:
        part.unlink(missing_ok=True)
    return raw


def main() -> int:
    """Command line for tools without a Python session. Input comes on stdin (a heredoc), as plain text:
    JSON there trips Claude Code's shell safety check."""
    import argparse
    ap = argparse.ArgumentParser(prog="research.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, text in (("gather", "stdin: ASK:, ME:, then Q: / S: / U: lines"), ("find", "search the saved pages"),
                       ("draft", "stdin: the report in Markdown"), ("fix", "stdin: <<<< old ==== new >>>> blocks and KEEP: lines")):
        s = sub.add_parser(name, help=text)
        s.add_argument("workdir")
        if name != "find":
            s.add_argument("--more", action="store_true", help="save this part of a long input and wait for the rest")
        if name == "find":
            s.add_argument("queries", nargs="+")
            s.add_argument("--url", action="append")
        if name == "draft":
            s.add_argument("--size", choices=list(TARGET), default="standard")
    g = sub.add_parser("guide", help="print a reference guide")
    g.add_argument("name")
    a = ap.parse_args()
    if a.cmd == "guide":
        folder = Path(__file__).resolve().parents[1] / "references"
        f = folder / (Path(a.name).stem + ".md")
        print(f.read_text(encoding="utf-8") if f.is_file() else "Guides: " + ", ".join(sorted(p.stem for p in folder.glob("*.md"))))
        return 0
    if a.cmd == "find":
        for u in a.url or [""]:
            find(a.workdir, *a.queries, url=u)
        return 0
    raw = _whole_input(Path(a.workdir), a.cmd, sys.stdin.read(), a.more)
    if a.more:
        print("Part saved, nothing has run yet. Send the next part; leave out --more on the last one.")
        return 0
    if a.cmd == "gather":
        ask, me, questions = _parse_gather(raw)
        if not questions:
            print("Nothing to search. Give at least one Q: line followed by S: lines.")
            return 1
        gather(a.workdir, questions, ask=ask, me=me)
    elif a.cmd == "draft":
        if len(raw.split()) < 20:
            print("No report on stdin. Use: research.py draft <workdir> <<'REPORT' ... REPORT")
            return 1
        draft(a.workdir, raw, a.size)
    else:
        edits, keep = _parse_fix(raw)
        if raw.count("<<<<") != len(edits):
            print("Could not read the edits. Put <<<<, ==== and >>>> each on a line of their own.")
            return 1
        fix(a.workdir, edits, keep=keep)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
