"""
Testes dos parsers de HTML da FACEPE e do CNPq (pipeline/sources/*/parser.py).

Os sites mudam de layout sem aviso (aconteceu com os dois em 2026 e a coleta
passou a devolver 0 links em silencio). Estes testes usam trechos minimos do HTML
real de cada pagina: se um seletor quebrar de novo, o CI acusa.
"""

from __future__ import annotations

from datetime import datetime

from pipeline.sources.cnpq.parser import extract_pdf_links_from_detail, parse_open_calls
from pipeline.sources.facepe.parser import parse_calls

FACEPE_HTML = """
<div id="lista-agrupada-editais">
  <div class="card-edital-grupo">
    <div class="header-edital-pai facepe-board">
      <div class="info-principal">
        <h4 class="titulo-pai"><strong>40/2026</strong> - Edital Facepe N 40/2026 Programa de Bolsas</h4>
        <span class="data-pub">Publicado em: 23 de dezembro de 2026</span>
      </div>
      <div class="acao-principal"><a class="btn-download-principal" href="https://x.br/Edital_40.pdf">Baixar</a></div>
    </div>
    <div class="container-sub-arquivos">
      <span class="data-pub">Publicado em: 24 de dezembro de 2026</span>
      <a href="https://x.br/errata.pdf">Errata</a>
    </div>
  </div>
  <div class="card-edital-grupo">
    <div class="header-edital-pai facepe-board">
      <h4 class="titulo-pai"><strong>33/2026</strong> - Resultado final do Edital 33/2026</h4>
      <span class="data-pub">Publicado em: 22 de outubro de 2026</span>
      <a class="btn-download-principal" href="https://x.br/resultado.pdf">Baixar</a>
    </div>
  </div>
  <div class="card-edital-grupo">
    <div class="header-edital-pai facepe-board">
      <h4 class="titulo-pai"><strong>10/2025</strong> - Edital 10/2025 Antigo</h4>
      <span class="data-pub">Publicado em: 5 de maio de 2025</span>
      <a class="btn-download-principal" href="https://x.br/antigo.pdf">Baixar</a>
    </div>
  </div>
</div>
"""


def test_facepe_pega_so_edital_principal_do_ano_alvo():
    calls = parse_calls(FACEPE_HTML, target_year=2026)

    # resultado (acessorio) e edital de 2025 (outro ano) ficam de fora
    assert [c.pdf_url for c in calls] == ["https://x.br/Edital_40.pdf"]


def test_facepe_usa_a_data_do_cabecalho_e_nao_a_dos_anexos():
    calls = parse_calls(FACEPE_HTML, target_year=2026)

    assert calls[0].publication_date == datetime(2026, 12, 23)


def test_facepe_layout_desconhecido_devolve_vazio():
    assert parse_calls("<div class='edital clearfix'><h5>1/2026 Edital</h5></div>", 2026) == []


CNPQ_INDEX_HTML = """
<div class="item visualIEFloatFix">
  <h2 class="headline"><a class="summary url" href="/cnpq/pt-br/chamadas/x/chamada-no-31-2026/chamada-publica-cnpq-N-31-2026">Chamada 31/2026</a></h2>
  <p>Inscrições: 26/10/2026 a 08/12/2026</p>
</div>
<div class="item visualIEFloatFix">
  <h2 class="headline"><a class="summary url" href="/cnpq/pt-br/chamadas/x/chamada-no-23-2026/chamada-publica-cnpq-N-23-2026">Chamada 23/2026</a></h2>
  <p>Inscrições: 19/11/2026 a 01/03/2027</p>
</div>
"""

CNPQ_DETAIL_HTML = """
<a href="/cnpq/pt-br/acesso-a-informacao/carta-de-servicos.pdf">Carta de serviços</a>
<div id="parent-fieldname-text">
  <ul>
    <li><a href="/cnpq/x/chamada-no-31-2026/chamada31.pdf">Chamada</a></li>
    <li><a href="/cnpq/x/chamada-no-31-2026/Anexo_I.xls">Anexo I</a></li>
    <li><a href="/cnpq/x/chamada-no-31-2026/FAQ31.pdf">FAQ</a></li>
  </ul>
</div>
"""


def test_cnpq_lista_chamadas_abertas_com_data_de_inscricao():
    calls = parse_open_calls(CNPQ_INDEX_HTML, "https://www.gov.br/cnpq/pt-br/chamadas/abertas-para-submissao")

    assert [c.detail_url.rsplit("/", 1)[-1] for c in calls] == [
        "chamada-publica-cnpq-N-31-2026",
        "chamada-publica-cnpq-N-23-2026",
    ]
    assert calls[0].inscription_start_date == datetime(2026, 10, 26)


def test_cnpq_pega_so_o_pdf_chamada_e_ignora_anexo_faq_e_rodape():
    pdfs = extract_pdf_links_from_detail(CNPQ_DETAIL_HTML, "https://www.gov.br/cnpq/pt-br/chamadas/x/detalhe")

    assert pdfs == ["https://www.gov.br/cnpq/x/chamada-no-31-2026/chamada31.pdf"]
