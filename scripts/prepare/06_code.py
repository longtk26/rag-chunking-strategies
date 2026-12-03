"""RepoQA -> datasets/large/06_code (code-aware chunking).

60 real repositories in six languages (Python, C++, Java, TypeScript, Rust,
Go); one document per source file. Questions are RepoQA "needle" functions:
a natural-language description of what a function does, written without
naming it. Evidence = the needle function's full source, located by the byte
offsets RepoQA ships. Every other file of each repo stays as a distractor.

Source: https://github.com/evalplus/repoqa  (Apache-2.0; the code itself is
under each repository's own license)
"""

import argparse
import json

from common import RAW, SEED, Writer, download, sample

URL = "https://github.com/evalplus/repoqa/releases/download/dev-dataset/repoqa-2024-06-23.json"


def char_span(content, start_byte, end_byte):
    """Convert byte offsets (UTF-8) into (start_char, text)."""
    b = content.encode("utf-8")
    start = len(b[:start_byte].decode("utf-8", errors="ignore"))
    text = b[start_byte:end_byte].decode("utf-8", errors="ignore")
    return start, text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-questions", type=int, default=2000)
    args = ap.parse_args()

    path = download(URL, RAW / "06_code__repoqa_repos" / "repoqa-2024-06-23.json")
    data = json.load(open(path, encoding="utf-8"))

    w = Writer("06_code", strategy="code", source="RepoQA 2024-06-23 (Search Needle Function)",
               license="Apache-2.0 (dataset); code under each repo's license",
               url="https://github.com/evalplus/repoqa", scope="corpus",
               notes="One doc per source file (id '<repo>:<path>'). Question = description of a "
                     "needle function; evidence = its full source. question.meta.repo lets an "
                     "eval restrict retrieval to that repository.")

    candidates = []
    for lang, repos in data.items():
        for r in repos:
            repo = r["repo"]
            for fpath, content in r["content"].items():
                w.add_doc(f"{repo}:{fpath}", content, title=f"{repo}/{fpath}",
                          repo=repo, path=fpath, language=lang, topic=r.get("topic", ""))
            for nd in r["needles"]:
                doc_id = f"{repo}:{nd['path']}"
                content = r["content"][nd["path"]]
                start, code = char_span(content, nd["start_byte"], nd["end_byte"])
                if nd["name"] not in code:
                    w.skip("needle name not inside its byte span")
                    continue
                ev = w.evidence(doc_id, code, start)
                if ev is None:
                    w.skip("byte span did not map to text")
                    continue
                candidates.append(dict(
                    qid=f"repoqa-{lang}-{repo.replace('/', '__')}-{nd['name']}",
                    question=nd["description"].strip(), answer=nd["name"], ev=ev,
                    repo=repo, language=lang, path=nd["path"],
                    lines=[nd["start_line"], nd["end_line"]]))

    seen = set()
    for q in sample(candidates, args.max_questions, SEED):
        qid = q["qid"]
        while qid in seen:  # same function name twice in one repo
            qid += "_"
        seen.add(qid)
        w.add_question(qid, q["question"], q["answer"], "single", [q["ev"]],
                       repo=q["repo"], language=q["language"], path=q["path"], lines=q["lines"])
    w.write()


if __name__ == "__main__":
    main()
