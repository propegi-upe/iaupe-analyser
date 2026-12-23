from pathlib import Path

from db.editais import save
from pdf_pipeline.extractor import extract_text_from_pdf_bytes, extract_text_from_pdf_url
from .date_parser import parse_data_limit_submissao
from .retry_policy import retry_analyze_text
from .source_registry import get_source_config


def ingest_single(url_pdf: str, source_key: str | None, from_file: str | None = None) -> str:
    """
    Processa UM edital avulso e grava no MongoDB (extrair texto, analisar com IA, salvar).

    Serve para editais que a coleta automatica nao traz (ex.: um edital especifico
    escolhido a mao, ou um PDF que so existe no computador). `url_pdf` e a chave do
    edital no banco (e o que o site usa para montar o link da pagina de detalhe).

    - `from_file`: caminho de um PDF local. Quando informado, o texto vem dele em vez
      de ser baixado de `url_pdf` - util quando a URL final ainda nao esta no ar.

    Nao envia e-mails: quem quiser avisar docentes depois usa
    `main.py --notify-editais`.

    Retorna o status do `save` (inserted | updated | disabled) ou "sem-texto" /
    "erro-analise" quando nao ha o que gravar com sucesso.
    """
    source_id, _ = get_source_config(source_key)

    if from_file:
        content = Path(from_file).read_bytes()
        texto = extract_text_from_pdf_bytes(content, from_file)
    else:
        texto = extract_text_from_pdf_url(url_pdf)

    if not texto:
        print("Texto vazio: nada foi gravado.")
        return "sem-texto"

    resultado = retry_analyze_text(texto, url_pdf)
    data_limit_submissao = parse_data_limit_submissao(resultado.get("data_limit_submissao"))

    status = save(
        url_pdf,
        resultado,
        fonte=source_id,
        texto_preview=texto,
        data_limit_submissao=data_limit_submissao,
    )

    if resultado.get("erro"):
        print(f"Analise com erro ({resultado.get('erro')}); gravado com status=erro. Repita depois.")
        return "erro-analise"

    print(f"💾 MongoDB: {status} | fonte={source_id} | prazo={data_limit_submissao}")
    return status
