"""Reciprocal Rank Fusion (RRF) algorithm for hybrid search."""

from dataclasses import dataclass
from typing import Any


@dataclass
class SearchResult:
    """Represents a search result with score and metadata."""

    id: str
    content: str
    score: float
    metadata: dict[str, Any]


def reciprocal_rank_fusion(
    result_lists: list[list[SearchResult]],
    k: int = 60,
) -> list[SearchResult]:
    """
    Apply Reciprocal Rank Fusion to combine multiple ranked result lists.

    RRF Score = sum(1 / (k + rank_i)) for each result list

    Args:
        result_lists: List of ranked result lists from different search methods
        k: RRF constant (typically 60)

    Returns:
        Combined and re-ranked list of results
    """
    # Dictionary to accumulate RRF scores by result ID
    rrf_scores: dict[str, float] = {}
    result_map: dict[str, SearchResult] = {}

    for results in result_lists:
        for rank, result in enumerate(results, start=1):
            # Calculate RRF contribution from this ranking
            rrf_score = 1.0 / (k + rank)

            # Accumulate scores
            if result.id in rrf_scores:
                rrf_scores[result.id] += rrf_score
            else:
                rrf_scores[result.id] = rrf_score
                result_map[result.id] = result

    # Sort by RRF score descending
    sorted_ids = sorted(rrf_scores.keys(), key=lambda x: rrf_scores[x], reverse=True)

    # Build final result list with updated scores
    fused_results = []
    for result_id in sorted_ids:
        result = result_map[result_id]
        # Update the score to the RRF score
        fused_result = SearchResult(
            id=result.id,
            content=result.content,
            score=rrf_scores[result_id],
            metadata=result.metadata,
        )
        fused_results.append(fused_result)

    return fused_results


def normalize_scores(results: list[SearchResult]) -> list[SearchResult]:
    """
    Normalize scores to 0-1 range using min-max normalization.

    Args:
        results: List of search results with scores

    Returns:
        Results with normalized scores
    """
    if not results:
        return results

    scores = [r.score for r in results]
    min_score = min(scores)
    max_score = max(scores)

    # Avoid division by zero
    score_range = max_score - min_score
    if score_range == 0:
        return [
            SearchResult(
                id=r.id,
                content=r.content,
                score=1.0,
                metadata=r.metadata,
            )
            for r in results
        ]

    return [
        SearchResult(
            id=r.id,
            content=r.content,
            score=(r.score - min_score) / score_range,
            metadata=r.metadata,
        )
        for r in results
    ]
