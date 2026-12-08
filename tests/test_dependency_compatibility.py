"""Offline checks for the API and vector-store dependency upgrades."""
import sys
from pathlib import Path

import chromadb
import pytest
from opentelemetry import trace
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src/04-capstone'))
from app import main


@pytest.fixture(scope="session", autouse=True)
def close_test_tracing():
    yield
    trace.get_tracer_provider().shutdown()


class FakeMCP:
    def __init__(self, command):
        self.closed = False

    def initialize(self):
        return {'serverInfo': {'name': 'test'}}

    def list_tools(self):
        return [{'name': 'test-tool'}]

    def shutdown(self):
        self.closed = True


def test_api_lifespan_validation_and_streaming(monkeypatch):
    monkeypatch.setattr(main, 'MCPClient', FakeMCP)
    monkeypatch.setattr(main, 'run_agent', lambda query, mcp: iter([{'type': 'text', 'text': query}]))
    with TestClient(main.app) as client:
        assert client.get('/health').json() == {'status': 'ok'}
        assert client.get('/').status_code == 200
        assert client.get('/tools').json() == {'tools': [{'name': 'test-tool'}]}
        assert client.post('/chat', json={}).status_code == 422
        response = client.post('/chat', json={'query': 'offline test'})
        assert response.status_code == 200
        assert response.headers['content-type'].startswith('text/event-stream')
        assert 'offline test' in response.text and 'data: [DONE]' in response.text
        assert client.post('/approvals/test', json={'approved': False}).json()['recorded']['approved'] is False
        mcp = main.app.state.mcp
    assert mcp.closed


def test_local_vector_store_persistence_and_query(tmp_path):
    client = chromadb.PersistentClient(path=str(tmp_path / 'chroma'))
    collection = client.create_collection('offline-regression', embedding_function=None)
    collection.add(ids=['first', 'second'], embeddings=[[1.0, 0.0], [0.0, 1.0]], documents=['first text', 'second text'])
    reopened = chromadb.PersistentClient(path=str(tmp_path / 'chroma')).get_collection('offline-regression', embedding_function=None)
    assert reopened.count() == 2
    result = reopened.query(query_embeddings=[[1.0, 0.0]], n_results=1)
    assert result['ids'] == [['first']]
    assert result['documents'] == [['first text']]
