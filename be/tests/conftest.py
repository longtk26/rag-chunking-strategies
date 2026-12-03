"""Shared fixtures: sample documents of every kind, and offline fake
dependencies so strategies that need an embedder or an LLM can be tested
without downloading a model or paying for API calls."""

import hashlib
import re

import numpy as np
import pytest

from src.modules.chunking.ports.output import StrategyDeps
from src.modules.shared.domain.entities import DocumentEntity
from src.modules.shared.ports import ILLM, IEmbedder


class FakeEmbedder(IEmbedder):
    """Bag-of-words hashed into 256 dims: similar words -> similar vectors.
    Deterministic and instant; good enough to exercise semantic chunking."""

    @property
    def name(self) -> str:
        return "fake-hash-256"

    def embed(self, texts: list[str]) -> np.ndarray:
        out = np.zeros((len(texts), 256), dtype=np.float32)
        for i, t in enumerate(texts):
            for w in re.findall(r"[a-z]+", t.lower()):
                out[i, int(hashlib.md5(w.encode()).hexdigest(), 16) % 256] += 1
        norms = np.linalg.norm(out, axis=1, keepdims=True)
        return out / np.maximum(norms, 1e-12)


class FakeLLM(ILLM):
    """Answers every prompt by echoing the sentences of its last paragraph,
    one per line: a stand-in for propositions / context sentences."""

    @property
    def name(self) -> str:
        return "fake-llm"

    def complete(self, prompt: str, *, system: str | None = None, max_tokens: int = 4000) -> str:
        body = prompt.strip().split("\n\n")[-1]
        return "\n".join(s.strip() for s in re.split(r"(?<=[.!?])\s+", body) if s.strip())


@pytest.fixture
def fake_deps() -> StrategyDeps:
    emb, llm = FakeEmbedder(), FakeLLM()
    return StrategyDeps(embedder_factory=lambda: emb, llm_factory=lambda: llm)


PROSE = (
    "Kestrel Bay runs a water treatment works. The night shift starts at 22:00. "
    "Pump P-2 was running on its backup motor because the primary motor tripped.\n\n"
    "At midnight the chlorine residual was 1.8 milligrams per litre. The target band is 1.5 to 2.0. "
    "Clarifier two had floc carryover, so the inlet gate was closed to 52 percent.\n\n"
    "Daily production was 38.6 megalitres, below the March average of 40."
)

MARKDOWN = """# Larkspur Queue

Larkspur is a message queue.

## Limits

### Free plan

Messages up to 64 KB. Retention is 1 day.

### Team plan

Messages up to 1 MB. Retention is 14 days.

## Billing

Invoices are sent monthly.
"""

CODE = '''import os


class Cart:
    """A shopping cart."""

    def __init__(self):
        self.items = []

    def add(self, sku, qty=1):
        self.items.append((sku, qty))
        return len(self.items)


def total(cart, prices):
    return sum(prices[s] * q for s, q in cart.items)
'''

TABLE = """| Segment | 2019 | 2018 |
|---|---|---|
| Transportation | 4,200 | 3,900 |
| Industrial | 1,100 | 1,050 |
| Communications | 700 | 690 |

Revenue grew in all segments. Transportation grew the most because of new contracts.
"""

TRANSCRIPT = "\n".join(
    [
        "Chair: Let's start with the budget for next year.",
        "Kim: The budget is up four percent, mostly for road repairs.",
        "Lee: Road repairs on Main Street will take six weeks.",
        "Chair: Next item, the library opening hours.",
        "Ng: The library will open on Sundays from noon to five.",
        "Kim: Sunday opening needs two more librarians.",
    ]
)

CONTRACT = """ARTICLE 1. DEFINITIONS

1.1 "Agreement" means this lease. 1.2 "Premises" means Suite 400.

ARTICLE 2. TERM

2.1 The term is five years. 2.2 The tenant may renew once for three years, by notice six months before expiry.

ARTICLE 3. RENT

3.1 Rent is $12,000 per month. 3.2 Rent increases by 3 percent each year.
"""

SAMPLE_DOCS = {
    "prose": DocumentEntity(id="prose", title="Shift log", text=PROSE),
    "markdown": DocumentEntity(id="md", title="Larkspur docs", text=MARKDOWN),
    "code": DocumentEntity(id="repo:src/cart.py", title="src/cart.py", text=CODE, meta={"language": "python"}),
    "table": DocumentEntity(id="table", title="Segments", text=TABLE),
    "transcript": DocumentEntity(id="meeting", title="Council meeting", text=TRANSCRIPT),
    "contract": DocumentEntity(id="lease", title="Office lease", text=CONTRACT),
    "one_line": DocumentEntity(id="short", title="Short", text="Just one short sentence."),
}


@pytest.fixture(params=sorted(SAMPLE_DOCS))
def sample_doc(request) -> DocumentEntity:
    return SAMPLE_DOCS[request.param]
