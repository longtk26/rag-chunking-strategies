"""The contract every strategy must meet, on every kind of document.

Run it while you implement a strategy:   make test k=recursive
Unimplemented strategies are skipped, so this file goes green step by step.
"""

import pytest

from src.modules.chunking.infrastructure.strategies import all_strategies
from src.modules.chunking.infrastructure.validation import validate_chunks
from src.modules.shared.domain.entities import DocumentEntity

STRATEGIES = sorted(all_strategies())


def make(name, deps, **params):
    cls = all_strategies()[name]
    return cls(cls.Params(**params), deps)


def chunk_or_skip(strategy, doc):
    try:
        return strategy.chunk(doc)
    except NotImplementedError:
        pytest.skip(f"{strategy.name} not implemented yet")


@pytest.mark.parametrize("name", STRATEGIES)
def test_contract_on_every_kind_of_document(name, sample_doc, fake_deps):
    strategy = make(name, fake_deps)
    chunks = chunk_or_skip(strategy, sample_doc)
    assert validate_chunks(strategy, sample_doc, chunks) == []


@pytest.mark.parametrize("name", STRATEGIES)
def test_empty_document_gives_no_chunks(name, fake_deps):
    strategy = make(name, fake_deps)
    assert chunk_or_skip(strategy, DocumentEntity(id="empty", text="   \n  ")) == []


@pytest.mark.parametrize("name", STRATEGIES)
def test_deterministic(name, sample_doc, fake_deps):
    strategy = make(name, fake_deps)
    first = chunk_or_skip(strategy, sample_doc)
    assert first == strategy.chunk(sample_doc), "same input must give the same chunks"


@pytest.mark.parametrize("name", STRATEGIES)
def test_default_params_are_valid(name):
    cls = all_strategies()[name]
    cls.Params()  # defaults must validate
    assert cls.name == name and cls.title and cls.summary
