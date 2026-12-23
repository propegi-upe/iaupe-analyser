"""
Testes da ingestao avulsa de um edital (pipeline/orchestration/manual_ingest.py).

Extracao, IA e MongoDB sao substituidos por fakes (monkeypatch): o teste so
confere o encadeamento texto -> analise -> save e o que e passado ao save.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pipeline.orchestration.manual_ingest as manual_ingest


def _patch(monkeypatch, *, texto="texto do edital", resultado=None):
    chamadas = {}

    def fake_from_url(url):
        chamadas["url"] = url
        return texto

    def fake_from_bytes(content, label, max_pages=None):
        chamadas["bytes"] = content
        return texto

    def fake_save(url_pdf, resultado, fonte, texto_preview=None, data_limit_submissao=None, data_publicacao=None):
        chamadas["save"] = {
            "url_pdf": url_pdf,
            "fonte": fonte,
            "data_limit_submissao": data_limit_submissao,
            "resultado": resultado,
        }
        return "inserted"

    monkeypatch.setattr(manual_ingest, "extract_text_from_pdf_url", fake_from_url)
    monkeypatch.setattr(manual_ingest, "extract_text_from_pdf_bytes", fake_from_bytes)
    monkeypatch.setattr(
        manual_ingest,
        "retry_analyze_text",
        lambda t, u: resultado if resultado is not None else {"data_limit_submissao": "2026-05-29"},
    )
    monkeypatch.setattr(manual_ingest, "save", fake_save)
    return chamadas


def test_ingere_por_url_e_grava_com_fonte_e_prazo(monkeypatch):
    chamadas = _patch(monkeypatch)

    status = manual_ingest.ingest_single("https://x.org/a.pdf", "cnpq")

    assert status == "inserted"
    assert chamadas["url"] == "https://x.org/a.pdf"
    assert chamadas["save"]["fonte"] == "cnpq"
    assert chamadas["save"]["data_limit_submissao"] == datetime(2026, 5, 29, tzinfo=timezone.utc)


def test_com_arquivo_local_nao_baixa_da_url(monkeypatch, tmp_path):
    chamadas = _patch(monkeypatch)
    pdf = tmp_path / "edital.pdf"
    pdf.write_bytes(b"%PDF-fake")

    manual_ingest.ingest_single("https://site.org/edital.pdf", "finep", from_file=str(pdf))

    assert "url" not in chamadas
    assert chamadas["bytes"] == b"%PDF-fake"
    # a chave gravada continua sendo a URL publica, nao o caminho local
    assert chamadas["save"]["url_pdf"] == "https://site.org/edital.pdf"
    assert chamadas["save"]["fonte"] == "finep"


def test_texto_vazio_nao_grava(monkeypatch):
    chamadas = _patch(monkeypatch, texto="")

    status = manual_ingest.ingest_single("https://x.org/a.pdf", "capes")

    assert status == "sem-texto"
    assert "save" not in chamadas


def test_analise_com_erro_e_sinalizada(monkeypatch):
    _patch(monkeypatch, resultado={"erro": "503"})

    status = manual_ingest.ingest_single("https://x.org/a.pdf", "capes")

    assert status == "erro-analise"
