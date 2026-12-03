import json
import os
import sys

import pytest

AQUI = os.path.dirname(os.path.abspath(__file__))
os.environ["IDIOMAS_DIR"] = os.path.join(AQUI, "..", "..", "..", "config", "idiomas")
sys.path.insert(0, os.path.dirname(AQUI))
import lambda_function as lf  # noqa: E402

FRASE_EN = "Hello, I would like to know how to prepare for my blood test"
FRASE_PT = "Bom dia, queria saber como me preparar para o exame de sangue"


class ComprehendFalso:
    def __init__(self, linguas=None, falhar=False):
        self.linguas = linguas if linguas is not None else []
        self.falhar = falhar
        self.textos = []

    def detect_dominant_language(self, Text):
        self.textos.append(Text)
        if self.falhar:
            raise TimeoutError("simulado")
        return {"Languages": self.linguas}


@pytest.fixture
def comprehend(monkeypatch):
    def _criar(linguas=None, falhar=False):
        falso = ComprehendFalso(linguas, falhar)
        monkeypatch.setattr(lf, "_comprehend", falso)
        return falso
    return _criar


def evento(texto):
    params = {} if texto is None else {"texto": texto}
    return {"Details": {"ContactData": {"ContactId": "t-idioma"}, "Parameters": params}}


# --- registro real (config/idiomas) ---

def test_registro_real_carregado():
    assert lf._REGISTRO["padrao"] == "pt_BR"
    assert lf._REGISTRO["mapa"]["en"] == "en_US"
    assert lf._REGISTRO["mapa"]["pt"] == "pt_BR"


# --- deteccao ---

def test_ingles_detectado(comprehend):
    comprehend([{"LanguageCode": "en", "Score": 0.98}])
    assert lf.lambda_handler(evento(FRASE_EN), None) == {
        "status": "DETECTADO", "idioma": "en_US", "confianca": "0.98", "motivo": ""}


def test_portugues_detectado(comprehend):
    comprehend([{"LanguageCode": "pt", "Score": 0.99}])
    r = lf.lambda_handler(evento(FRASE_PT), None)
    assert r["status"] == "DETECTADO" and r["idioma"] == "pt_BR"


def test_codigo_com_regiao_casa_com_base(comprehend):
    comprehend([{"LanguageCode": "pt-BR", "Score": 0.95}])
    assert lf.lambda_handler(evento(FRASE_PT), None)["idioma"] == "pt_BR"


def test_confianca_baixa_mantem_padrao(comprehend):
    comprehend([{"LanguageCode": "en", "Score": 0.62}, {"LanguageCode": "pt", "Score": 0.30}])
    assert lf.lambda_handler(evento(FRASE_EN), None) == {
        "status": "INDEFINIDO", "idioma": "pt_BR", "confianca": "0.62",
        "motivo": "confianca_baixa"}


def test_limiar_e_inclusivo(comprehend):
    comprehend([{"LanguageCode": "en", "Score": 0.80}])
    assert lf.lambda_handler(evento(FRASE_EN), None)["status"] == "DETECTADO"


def test_idioma_fora_do_registro(comprehend):
    comprehend([{"LanguageCode": "es", "Score": 0.97}])
    r = lf.lambda_handler(evento("Hola, quisiera saber como prepararme para el examen"), None)
    assert r == {"status": "INDEFINIDO", "idioma": "pt_BR", "confianca": "0.97",
                 "motivo": "idioma_nao_suportado"}


def test_resposta_vazia_do_comprehend(comprehend):
    comprehend([])
    r = lf.lambda_handler(evento(FRASE_EN), None)
    assert r["status"] == "INDEFINIDO" and r["motivo"] == "confianca_baixa"


# --- custo e entrada ---

@pytest.mark.parametrize("texto", [None, "", "oi", "hi", "   bom   dia   ", "x" * 19])
def test_texto_curto_nao_chama_comprehend(comprehend, texto):
    falso = comprehend([{"LanguageCode": "en", "Score": 0.99}])
    r = lf.lambda_handler(evento(texto), None)
    assert r == {"status": "INDEFINIDO", "idioma": "pt_BR", "confianca": "",
                 "motivo": "texto_curto"}
    assert falso.textos == []


def test_envia_no_maximo_300_caracteres(comprehend):
    falso = comprehend([{"LanguageCode": "en", "Score": 0.99}])
    lf.lambda_handler(evento(FRASE_EN * 20), None)
    assert len(falso.textos[0]) == 300


# --- falhas ---

def test_erro_no_comprehend_cai_no_padrao(comprehend):
    comprehend(falhar=True)
    assert lf.lambda_handler(evento(FRASE_EN), None) == {
        "status": "ERRO", "idioma": "pt_BR", "confianca": "", "motivo": "erro"}


def test_sem_registro_usa_fallback(monkeypatch, comprehend):
    falso = comprehend([{"LanguageCode": "en", "Score": 0.99}])
    monkeypatch.setattr(lf, "_REGISTRO", None)
    r = lf.lambda_handler(evento(FRASE_EN), None)
    assert r["status"] == "ERRO" and r["idioma"] == "pt_BR"
    assert falso.textos == []


def _escrever(pasta, nome, dados):
    with open(os.path.join(pasta, nome), "w", encoding="utf-8") as f:
        json.dump(dados, f)


def test_registro_sem_padrao_e_invalido(tmp_path):
    _escrever(tmp_path, "en_US.json", {"codigo": "en_US", "padrao": False, "codigos_detector": ["en"]})
    with pytest.raises(ValueError):
        lf.carregar_registro(str(tmp_path))


def test_codigo_de_detector_repetido_e_invalido(tmp_path):
    _escrever(tmp_path, "pt_BR.json", {"codigo": "pt_BR", "padrao": True, "codigos_detector": ["pt"]})
    _escrever(tmp_path, "pt_PT.json", {"codigo": "pt_PT", "padrao": False, "codigos_detector": ["pt"]})
    with pytest.raises(ValueError):
        lf.carregar_registro(str(tmp_path))


def test_novo_idioma_entra_so_pelo_json(tmp_path, monkeypatch, comprehend):
    _escrever(tmp_path, "pt_BR.json", {"codigo": "pt_BR", "padrao": True, "codigos_detector": ["pt"]})
    _escrever(tmp_path, "es_ES.json", {"codigo": "es_ES", "padrao": False, "codigos_detector": ["es"]})
    monkeypatch.setattr(lf, "_REGISTRO", lf.carregar_registro(str(tmp_path)))
    comprehend([{"LanguageCode": "es", "Score": 0.97}])
    r = lf.lambda_handler(evento("Hola, quisiera saber como prepararme para el examen"), None)
    assert r["status"] == "DETECTADO" and r["idioma"] == "es_ES"


# --- log e contrato ---

def test_log_sem_texto(comprehend, capsys):
    comprehend([{"LanguageCode": "en", "Score": 0.98}])
    lf.lambda_handler(evento(FRASE_EN), None)
    saida = capsys.readouterr().out
    assert FRASE_EN not in saida and "blood" not in saida
    log = json.loads(saida.strip().splitlines()[-1])
    assert log["codigo_detector"] == "en" and log["tamanho_texto"] == len(FRASE_EN)


def test_respostas_so_com_strings(comprehend):
    comprehend([{"LanguageCode": "en", "Score": 0.9}])
    for ev in [evento(FRASE_EN), evento("oi")]:
        assert all(isinstance(v, str) for v in lf.lambda_handler(ev, None).values())
