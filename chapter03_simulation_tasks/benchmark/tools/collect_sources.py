"""Download public evidence only; never execute downloaded code.

Usage: python tools/collect_sources.py (reruns reuse the original receipts).
"""
from __future__ import annotations

import concurrent.futures
import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
URLS = {
    "blastfoam-commit": "https://api.github.com/repos/synthetik-technologies/blastfoam/commits/master",
    "blastfoam-tree": "https://api.github.com/repos/synthetik-technologies/blastfoam/git/trees/4e6ee07a0c1fc4629ee7206804f4f1fe802ec64c?recursive=1",
    "blastfoam-license": "https://raw.githubusercontent.com/synthetik-technologies/blastfoam/4e6ee07a0c1fc4629ee7206804f4f1fe802ec64c/COPYING",
    "foam-commit": "https://api.github.com/repos/NLR-Theseus/cfdllmbench/commits/main",
    "foam-readme": "https://raw.githubusercontent.com/NLR-Theseus/cfdllmbench/main/README.md",
    "foam-tree": "https://api.github.com/repos/NLR-Theseus/cfdllmbench/git/trees/main?recursive=1",
    "agentbench-readme": "https://raw.githubusercontent.com/THUDM/AgentBench/main/README.md",
    "agentbench-commit": "https://api.github.com/repos/THUDM/AgentBench/commits/main",
    "mendeley": "https://data.mendeley.com/datasets/zv7y78twd9/2",
    "kristoffersen": "https://link.springer.com/article/10.1007/s00193-024-01161-w",
    "gavart": "https://link.springer.com/article/10.1007/s00193-023-01135-4",
    "gajewski": "https://link.springer.com/article/10.1007/s00193-020-00936-1",
    "fouchier": "https://www.sciencedirect.com/science/article/pii/S0950423017303546",
    "fouchier-crossref": "https://api.crossref.org/works/10.1016/j.jlp.2017.06.021",
    "xiao-crossref": "https://api.crossref.org/works/10.1016/j.jobe.2021.103111",
    "johansson": "https://research.chalmers.se/publication/203342",
    "brittle": "https://core.ac.uk/download/pdf/155787692.pdf",
    "beyer": "https://ntrl.ntis.gov/NTRL/dashboard/searchResults/titleDetail/ADP005331.xhtml",
    "joachim": "https://apps.dtic.mil/sti/pdfs/ADA367244.pdf",
    "examples": "https://www.blastfoam.org/examples/",
    "reconass": "https://www.blastfoam.org/examples/reconass-explosive-test.md/",
    "documentation": "https://www.blastfoam.org/documentation/",
    "openreview": "https://openreview.net/forum?id=kTcH1MnkjY",
}


def fetch(source_id, url):
    directory = ROOT / "sources/downloaded"
    directory.mkdir(parents=True, exist_ok=True)
    receipt = directory / f"{source_id}.receipt.json"
    if receipt.exists():
        return json.loads(receipt.read_text(encoding="utf-8"))
    record = {"source_id": source_id, "url": url,
              "accessed_at": datetime.now(timezone.utc).isoformat()}
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "BlastFoam-Benchmark-source-audit/1.0"})
        with urllib.request.urlopen(request, timeout=35) as response:
            data = response.read(30 * 1024 * 1024 + 1)
            if len(data) > 30 * 1024 * 1024:
                raise ValueError("evidence exceeds 30 MiB limit")
            kind = response.headers.get("Content-Type", "")
            extension = ".pdf" if data.startswith(b"%PDF") else ".json" if "json" in kind else ".html" if "html" in kind else ".txt"
            path = directory / (source_id + extension)
            path.write_bytes(data)
            record.update(http_status=response.status, final_url=response.url,
                          path=path.relative_to(ROOT).as_posix(), size_bytes=len(data),
                          sha256=hashlib.sha256(data).hexdigest(), content_type=kind)
    except Exception as error:
        record["error"] = f"{type(error).__name__}: {error}"
    receipt.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return record


if __name__ == "__main__":
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        records = list(pool.map(lambda pair: fetch(*pair), URLS.items()))
    for record in records:
        print(record["source_id"], record.get("http_status", record.get("error")), record.get("size_bytes", ""))
