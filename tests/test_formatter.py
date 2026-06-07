from app.rag.formatter import MarkdownFormatter


def test_formatter_outputs_markdown_sections_and_sources():
    answer = MarkdownFormatter().format(
        query="configure vlan",
        collection="router_x_docs",
        resolution_reason="test",
        records=[
            {
                "text": "Create VLAN 10.",
                "metadata": {
                    "product": "router-x",
                    "doc_name": "configuration-guide",
                    "section": "VLAN Setup",
                    "chunk_id": 0,
                    "source": "router-x/configuration-guide.md",
                },
            }
        ],
    )

    assert "## Answer" in answer
    assert "### VLAN Setup" in answer
    assert "## Sources" in answer

