"""Focused unit and service tests for deterministic, claim-aware citation excerpt selection."""

from __future__ import annotations

import uuid

from app.core.config import Settings
from app.rag.llm import (
    DirectEvidenceItem,
    GenerationResult,
    GroundedAnswerOutput,
)
from app.rag.prompts import GROUNDED_QA_PROMPT_VERSION
from app.schemas import ChatTurnRequest, ConversationCreate
from app.services.conversation_service import ConversationService
from app.services.rag_service import EXCERPT_FALLBACK_MESSAGE, build_deterministic_excerpt
from tests.test_rag_orchestration_phase93 import (
    _SpyGenerationProvider,
    _build_rag_service,
    _make_session_factory,
    _seed_doc_with_chunks,
)


def test_skips_copyright_front_matter_and_selects_methodology() -> None:
    """Chunk starting with publisher chrome/copyright selects the actual methodology sentences."""
    front_matter_chunk = (
        "TYPE Original Research\n"
        "PUBLISHED 04 February 2025\n"
        "DOI 10.3389/frai.2024.1508821\n"
        "OPEN ACCESS\n"
        "COPYRIGHT\n"
        "© 2025 Birihanu and Lendák. This is an open-access article distributed under the\n"
        "terms of the Creative Commons Attribution License (CC BY). The use, distribution or\n"
        "reproduction in other forums is permitted, provided the original author(s) and the\n"
        "copyright owner(s) are credited and that the original publication in this journal is cited,\n"
        "in accordance with accepted academic practice. No use, distribution or reproduction is\n"
        "permitted which does not comply with these terms.\n"
        "Current methods often ignore these correlations and miss valuable insights. "
        "This study proposes an explainable correlation-based anomaly detection method for ICS. "
        "The optimal window size of the data is determined using Long Short-Term Memory "
        "Networks—Autoencoder (LSTM-AE) and the correlation parameter set is extracted using "
        "the Pearson correlation. "
        "A Latent Correlation Matrix (LCM) is created from the correlation parameter set."
    )

    excerpt = build_deterministic_excerpt(
        front_matter_chunk,
        query="What problem does this paper address, and what datasets or methods are used?",
        claim_texts=[
            "The study determines window sizes using LSTM-AE, extracts Pearson correlation, and builds a Latent Correlation Matrix (LCM)."
        ],
        max_chars=360,
    )

    assert "use, distribution or reproduction" not in excerpt.lower()
    assert "copyright" not in excerpt.lower()
    assert "LSTM-AE" in excerpt or "Latent Correlation Matrix" in excerpt
    assert "Pearson correlation" in excerpt


def test_prefers_higher_overlap_and_direct_evidence_claim_signals() -> None:
    """Sentences with stronger claim/query overlap outrank generic background sentences."""
    chunk = (
        "Industrial control systems monitor physical infrastructure in critical facilities. "
        "Several studies in literature consider supervised classifiers in general settings. "
        "Specifically, Eq. (5) compares score S_t against static threshold tau=0.49 on SWaT using DPIT-301. "
        "Additional experiments discuss runtime overhead."
    )

    excerpt = build_deterministic_excerpt(
        chunk,
        query="How are attacks flagged?",
        claim_texts=["Eq. (5) compares score S_t against threshold tau=0.49 on SWaT using DPIT-301."],
        max_chars=140,
    )
    assert "DPIT-301" in excerpt
    assert "tau=0.49" in excerpt


def test_tied_sentence_scores_break_deterministically() -> None:
    """Ties break deterministically by claim/tech overlap, density, and earlier position."""
    chunk = (
        "Sensor calibration improves stability in water treatment facilities over time. "
        "Sensor drift affects measurement consistency across multiple treatment stages."
    )
    first = build_deterministic_excerpt(chunk, query="sensor", max_chars=90)
    second = build_deterministic_excerpt(chunk, query="sensor", max_chars=90)
    assert first == second
    assert first.startswith("Sensor calibration improves stability")


def test_boilerplate_only_chunk_returns_explicit_fallback() -> None:
    """Boilerplate-only or zero-match chunks return explicit fallback without failing citations."""
    boilerplate_chunk = (
        "OPEN ACCESS\n"
        "COPYRIGHT\n"
        "© 2025 Author. All rights reserved. This is an open-access article distributed under the "
        "terms of the Creative Commons Attribution License (CC BY). No use, distribution or "
        "reproduction is permitted which does not comply with these terms.\n"
        "https://example.org/license\n"
        "frontiersin.org\n"
        "09"
    )
    excerpt = build_deterministic_excerpt(
        boilerplate_chunk,
        query="What LSTM-AE parameters are used?",
        claim_texts=["LSTM-AE selects window size 128."],
    )
    assert excerpt == EXCERPT_FALLBACK_MESSAGE

    # Non-boilerplate chunk with zero content overlap also falls back instead of returning unrelated prose
    unrelated_chunk = "Botanical gardens cultivate ornamental ferns in humid glasshouses."
    excerpt_unrelated = build_deterministic_excerpt(
        unrelated_chunk,
        query="What LSTM-AE window size was evaluated on SWaT?",
        claim_texts=["SWaT uses window size 128."],
    )
    assert excerpt_unrelated == EXCERPT_FALLBACK_MESSAGE


def test_normalizes_soft_hyphens_ligatures_and_split_ids() -> None:
    """Soft hyphens, ligatures, and split hyphenated IDs normalize cleanly while preserving wording."""
    noisy_chunk = (
        "Water \ufb02ow anomalies create nega\xad tive effects in DPIT- 301 and LIT- 301 sensors. "
        "E\ufb03cient root cause identi\ufb01cation uses SHAP attribution."
    )
    excerpt = build_deterministic_excerpt(
        noisy_chunk,
        query="DPIT-301 LIT-301 anomalies",
        claim_texts=["DPIT-301 and LIT-301 sensors show negative effects."],
        max_chars=360,
    )
    assert "\xad" not in excerpt
    assert "\ufb02" not in excerpt
    assert "\ufb03" not in excerpt
    assert "\ufb01" not in excerpt
    assert "flow" in excerpt
    assert "negative" in excerpt
    assert "DPIT-301" in excerpt
    assert "LIT-301" in excerpt


def test_supporting_evidence_near_end_of_chunk_is_selected() -> None:
    """Evidence at the end of a multi-sentence chunk or oversized sentence is selected accurately."""
    multi_sentence = (
        "Background paragraph one explains standard industrial monitoring architectures. "
        "Background paragraph two outlines historical datasets from prior surveys. "
        "Background paragraph three summarizes general normalization schemes. "
        "In our final evaluation on Table 4, the weighted ensemble achieves ROC-AUC 0.9725 and F1 0.9690."
    )
    excerpt_multi = build_deterministic_excerpt(
        multi_sentence,
        query="What ensemble scores are reported?",
        claim_texts=["Table 4 reports weighted ensemble ROC-AUC 0.9725 and F1 0.9690."],
        max_chars=140,
    )
    assert "0.9725" in excerpt_multi
    assert "0.9690" in excerpt_multi

    # Oversized single sentence where relevant evidence is near the end
    long_single = (
        "The experimental setup encompasses preprocessing, stabilization trimming, "
        + " ".join(["auxiliary configuration detail"] * 18)
        + " yielding final SWaT AUC 0.87 and F1 0.74 with VAE-LSTM."
    )
    excerpt_single = build_deterministic_excerpt(
        long_single,
        query="VAE-LSTM SWaT AUC F1",
        claim_texts=["VAE-LSTM achieves AUC 0.87 and F1 0.74 on SWaT."],
        max_chars=120,
    )
    assert "0.87" in excerpt_single or "VAE-LSTM" in excerpt_single


def test_multiple_citations_provenance_and_determinism_in_rag_service() -> None:
    """RagService assigns distinct DB-backed excerpts across chunks, stays deterministic, and keeps provenance."""
    engine, SessionFactory = _make_session_factory()
    settings = Settings(_env_file=None, GEMINI_API_KEY="mock-key")
    try:
        with SessionFactory() as db:
            doc1, chunks1 = _seed_doc_with_chunks(
                db,
                title="Paper One",
                chunks_text=[
                    "COPYRIGHT © 2025. No use, distribution or reproduction is permitted. "
                    "We propose Pearson correlation and Latent Correlation Matrix (LCM) for ICS."
                ],
                publication_year=2025,
            )
            doc2, chunks2 = _seed_doc_with_chunks(
                db,
                title="Paper Two",
                chunks_text=[
                    "Prior survey overview. SWaT dataset has 495,000 normal and 449,919 attack samples."
                ],
                publication_year=2024,
            )

            convo = ConversationService().create_conversation(
                db=db,
                payload=ConversationCreate(
                    title="Multi Citation Excerpt Check",
                    document_scope_ids=[str(doc1.id), str(doc2.id)],
                ),
            )

            gen_provider = _SpyGenerationProvider(
                qa_handler=lambda *_a: GenerationResult(
                    answer=GroundedAnswerOutput(
                        abstained=False,
                        abstention_reason=None,
                        direct_evidence=[
                            DirectEvidenceItem(
                                statement="Paper One uses Pearson correlation and Latent Correlation Matrix (LCM).",
                                citation_ids=["C1"],
                            ),
                            DirectEvidenceItem(
                                statement="Paper Two evaluates SWaT with 495,000 normal samples.",
                                citation_ids=["C2"],
                            ),
                        ],
                        explanation="Pearson correlation and LCM [C1] are evaluated on SWaT [C2].",
                    ),
                    model="gemini-3.5-flash-lite",
                    prompt_version=GROUNDED_QA_PROMPT_VERSION,
                    used_citation_ids=["C1", "C2"],
                )
            )
            rag = _build_rag_service(
                settings=settings,
                qdrant_hits_fn=lambda *_: [
                    (str(chunks1[0].id), str(doc1.id), 1, 0.91),
                    (str(chunks2[0].id), str(doc2.id), 1, 0.89),
                ],
                gen_provider=gen_provider,
            )

            req = ChatTurnRequest(question="What method and SWaT sample counts are reported?")
            r1 = rag.answer_question(db=db, conversation_id=convo.id, request=req)
            r2 = rag.answer_question(db=db, conversation_id=convo.id, request=req)

            cits1 = {c.citation_id: c for c in r1.answer.citations}
            cits2 = {c.citation_id: c for c in r2.answer.citations}

            assert set(cits1.keys()) == {"C1", "C2"}
            assert cits1["C1"].excerpt == cits2["C1"].excerpt
            assert cits1["C2"].excerpt == cits2["C2"].excerpt

            assert "copyright" not in cits1["C1"].excerpt.lower()
            assert "Latent Correlation Matrix (LCM)" in cits1["C1"].excerpt
            assert cits1["C1"].chunk_id == chunks1[0].id
            assert cits1["C1"].document_id == doc1.id
            assert cits1["C1"].page_number == 1

            assert "495,000 normal" in cits1["C2"].excerpt
            assert cits1["C2"].chunk_id == chunks2[0].id
            assert cits1["C2"].document_id == doc2.id
            assert cits1["C2"].page_number == 1
    finally:
        engine.dispose()
