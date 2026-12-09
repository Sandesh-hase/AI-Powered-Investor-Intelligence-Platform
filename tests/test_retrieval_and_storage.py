import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from database.save_metrics import save_metrics
from ingestion.ingest_documents import ingest_document
from rag.kpi_extractor_rag import NoReportContentError, extract_financial_metrics
from vectorstore.azure_ai_search import AzureAISearchVectorStore


class RetrievalAndStorageTests(unittest.TestCase):
    def test_empty_context_fails_before_calling_openai(self):
        retriever = Mock()
        retriever.invoke.return_value = []
        with patch("rag.kpi_extractor_rag.get_structured_completion") as completion:
            with self.assertRaisesRegex(RuntimeError, "No report content found for Apple 2024"):
                extract_financial_metrics(retriever, "Apple", 2024)
        completion.assert_not_called()

    def test_save_metrics_handles_null_strings_and_lists(self):
        connection = Mock()
        engine = Mock()
        engine.begin.return_value.__enter__ = Mock(return_value=connection)
        engine.begin.return_value.__exit__ = Mock(return_value=False)
        with patch("database.save_metrics.get_engine", return_value=engine):
            save_metrics("Apple", 2024, {
                "risk_factors": None,
                "growth_drivers": "Services growth",
            })
            save_metrics("Apple", 2024, {
                "Top Risk Factors": ["First risk", "Second risk"],
                "Top Growth Drivers": None,
            })
        first = connection.execute.call_args_list[0].args[1]
        second = connection.execute.call_args_list[1].args[1]
        self.assertIsNone(first["risk_factors"])
        self.assertEqual(first["growth_drivers"], "Services growth")
        self.assertEqual(second["risk_factors"], "First risk\nSecond risk")
        self.assertIsNone(second["growth_drivers"])

    def test_partial_upload_fails_with_error_details(self):
        store = AzureAISearchVectorStore.__new__(AzureAISearchVectorStore)
        store.client = Mock()
        store.client.upload_documents.return_value = [
            SimpleNamespace(succeeded=True),
            SimpleNamespace(succeeded=False, key="failed-id", error_message="index full"),
        ]
        embeddings = Mock()
        embeddings.embed_query.return_value = [0.1]
        chunks = [SimpleNamespace(page_content="one"), SimpleNamespace(page_content="two")]
        with self.assertRaisesRegex(RuntimeError, "failed-id: index full"):
            store.upload_chunks(chunks, embeddings, "Apple", "2024", "2024_Apple.pdf")

    def test_ingestion_waits_for_search_index_before_saving(self):
        store = Mock()
        metrics = {"revenue": "42"}
        with patch("ingestion.ingest_documents.PDFToMarkdownConverter"), \
             patch("ingestion.ingest_documents.chunk_markdown", return_value=[]), \
             patch("ingestion.ingest_documents.extract_financial_metrics", side_effect=[
                 NoReportContentError("not indexed yet"), metrics
             ]) as extract, \
             patch("ingestion.ingest_documents.time.sleep") as sleep, \
             patch("ingestion.ingest_documents.save_metrics") as save:
            ingest_document("2024_Apple.pdf", Mock(), store)
        self.assertEqual(extract.call_count, 2)
        sleep.assert_called_once_with(5)
        save.assert_called_once_with(company="Apple", year=2024, metrics=metrics)


if __name__ == "__main__":
    unittest.main()
