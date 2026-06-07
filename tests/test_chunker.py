from app.ingestion.chunker import chunk_text


def test_chunk_text_preserves_section_title():
    chunks = chunk_text("# Guide\n\n## VLAN Setup\n\nCreate VLAN 10 and assign an interface.")

    assert chunks
    assert chunks[0]["section"] == "Guide"
    assert any(chunk["section"] == "VLAN Setup" for chunk in chunks)

