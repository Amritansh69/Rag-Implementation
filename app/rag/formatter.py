from __future__ import annotations


class MarkdownFormatter:
    def format(
        self,
        query: str,
        collection: str | None,
        resolution_reason: str,
        records: list[dict],
        direct_answer: str | None = None,
    ) -> str:
        if not collection:
            return (
                "## Clarification Needed\n\n"
                "I could not confidently determine which product documentation to search. "
                "Please include the product name or provide a collection explicitly."
            )
        if not records:
            return "## No Results\n\nI could not find relevant documentation for this query."

        parts = ["## Answer"]
        if direct_answer:
            parts.append(direct_answer.strip())
        else:
            parts.append(
                f"I found relevant documentation in `{collection}`. Review the sections below for the exact configuration details."
            )

        parts.extend(["", "## Search Context", f"- Query: `{query}`", f"- Collection: `{collection}`", f"- Resolver: {resolution_reason}", ""])
        parts.append("## Relevant Documentation")

        for record in records:
            meta = record["metadata"]
            title = meta.get("section") or meta.get("doc_name") or "Documentation"
            source = meta.get("source", "unknown source")
            chunk_id = meta.get("chunk_id", "?")
            parts.append(f"\n### {title}")
            parts.append(f"_Source: `{source}`, chunk `{chunk_id}`_")
            parts.append("")
            parts.append(record["text"].strip())

        parts.append("\n## Sources")
        seen = set()
        for record in records:
            meta = record["metadata"]
            label = (meta.get("doc_name"), meta.get("section"), meta.get("source"))
            if label in seen:
                continue
            seen.add(label)
            parts.append(f"- {meta.get('doc_name', 'Document')} - {meta.get('section', 'Section')} (`{meta.get('source', '')}`)")

        return "\n".join(parts)

