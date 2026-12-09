import asyncio
import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from langchain_openai import OpenAIEmbeddings
from openai import OpenAI
from fastapi.testclient import TestClient

import app
from llm.openai_client import get_chat_model, get_embeddings, get_openai_client, get_structured_completion
from rag.kpi_extractor_rag import FinancialMetrics
from routes.chat import ChatRequest, chat


class OpenAIIntegrationTests(unittest.TestCase):
    def test_application_starts_with_services_initialized(self):
        with patch("app.create_database") as create_database, \
             patch("app.create_tables") as create_tables, \
             patch("app.create_index") as create_index, \
             TestClient(app.app) as client:
            response = client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "healthy"})
        create_database.assert_called_once()
        create_tables.assert_called_once()
        create_index.assert_called_once()

    def test_clients_use_openai_and_default_models(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}, clear=True):
            client = get_openai_client()
            embeddings = get_embeddings()

        self.assertIsInstance(client, OpenAI)
        self.assertEqual(str(client.base_url), "https://api.openai.com/v1/")
        self.assertIsInstance(embeddings, OpenAIEmbeddings)
        self.assertEqual(embeddings.model, "text-embedding-3-small")
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(get_chat_model(), "gpt-4o-mini")

    def test_model_overrides_apply_to_embeddings_and_structured_extraction(self):
        parsed = FinancialMetrics(Revenue="42")
        client = Mock()
        client.beta.chat.completions.parse.return_value = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(parsed=parsed))]
        )
        with patch.dict(os.environ, {
            "OPENAI_API_KEY": "test-key",
            "OPENAI_CHAT_MODEL": "custom-chat",
            "OPENAI_EMBEDDING_MODEL": "text-embedding-ada-002",
        }, clear=True), patch("llm.openai_client.get_openai_client", return_value=client):
            self.assertEqual(get_embeddings().model, "text-embedding-ada-002")
            self.assertEqual(get_structured_completion("prompt", FinancialMetrics), parsed)

        self.assertEqual(client.beta.chat.completions.parse.call_args.kwargs["model"], "custom-chat")
        self.assertEqual(client.beta.chat.completions.parse.call_args.kwargs["response_format"], FinancialMetrics)

    def test_chat_uses_configured_model_and_retrieved_context(self):
        client = Mock()
        client.chat.completions.create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="answer"))]
        )
        retriever = Mock()
        retriever.invoke.return_value = [SimpleNamespace(page_content="report context")]
        with patch.dict(os.environ, {"OPENAI_CHAT_MODEL": "custom-chat"}, clear=True), \
             patch("routes.chat.AzureAISearchVectorStore"), \
             patch("routes.chat.Retriever", return_value=retriever), \
             patch("routes.chat.get_openai_client", return_value=client):
            result = asyncio.run(chat(ChatRequest(question="What happened?", company="Apple", year=2024)))

        self.assertEqual(result, {"answer": "answer"})
        retriever.invoke.assert_called_once_with(query="What happened?", company="Apple", year=2024)
        call = client.chat.completions.create.call_args.kwargs
        self.assertEqual(call["model"], "custom-chat")
        self.assertIn("report context", call["messages"][0]["content"])


if __name__ == "__main__":
    unittest.main()
