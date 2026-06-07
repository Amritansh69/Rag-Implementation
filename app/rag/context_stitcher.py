class ContextStitcher:
    def __init__(self, store, window: int = 1) -> None:
        self.store = store
        self.window = window

    def stitch(self, collection: str, hits: list[dict]) -> list[dict]:
        stitched: dict[str, dict] = {}
        for hit in hits:
            neighbors = self.store.get_neighbors(collection, hit["metadata"], self.window)
            for record in neighbors or [hit]:
                record_id = record["id"]
                stitched[record_id] = {
                    **record,
                    "score": max(hit.get("score", 0.0), record.get("score", 0.0)),
                }
        return sorted(
            stitched.values(),
            key=lambda item: (
                str(item["metadata"].get("source", "")),
                int(item["metadata"].get("chunk_id", 0)),
            ),
        )

