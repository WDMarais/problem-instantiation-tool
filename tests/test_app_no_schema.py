"""The app publishes no schema or docs pages: FastAPI's defaults would list every
/api route to anyone, with or without a token."""

import pytest
from fastapi.testclient import TestClient

from demo.app import app

client = TestClient(app)


@pytest.mark.parametrize("path", ["/openapi.json", "/docs", "/redoc"])
def test_no_schema_or_docs_page(path):
    assert client.get(path).status_code == 404
