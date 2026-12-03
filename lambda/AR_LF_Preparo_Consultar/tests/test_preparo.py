import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lambda_function as lf  # noqa: E402

TEXTO_PT = "Jejum de 8 horas. Agua e permitida. Em caso de duvida, confirme com a equipe da Ares."
TEXTO_EN = "Fast for 8 hours. Water is allowed. If in doubt, please check with the Ares team."


def entrada(nome, texto, versao="1"):
    campos = {"nome_exame": {"S": nome}, "versao": {"N": versao}}
    if texto is not None:
        campos["texto_preparo"] = {"S": texto}
    return {"M": campos}


class DynamoFalso:
    """Imita o GetItem com ProjectionExpression textos.#idi."""

    def __init__(self, itens, falhar=False):
        self.itens = itens
        self.falhar = falhar
        self.chamadas = []

    def get_item(self, **kw):
        self.chamadas.append(kw)
        if self.falhar:
            raise TimeoutError("simulado")
        item = self.itens.get(kw["Key"]["exame_codigo"]["S"])
        if item is None:
            return {}
        idioma = kw["ExpressionAttributeNames"]["#idi"]
        codigo = kw["Key"]["exame_codigo"]["S"]
        resposta = {"exame_codigo": {"S": codigo}}  # a chave sempre volta
        textos = item.get("textos", {}).get("M", {})
        if idioma in textos:
            resposta["textos"] = {"M": {idioma: textos[idioma]}}
        return {"Item": resposta}


@pytest.fixture
def banco(monkeypatch):
    falso = DynamoFalso({
        "GLICEMIA_JEJUM": {"textos": {"M": {
            "pt_BR": entrada("Glicemia de jejum", TEXTO_PT),
            "en_US": entrada("Fasting blood glucose", TEXTO_EN, "2"),
        }}},
        "SO_PORTUGUES": {"textos": {"M": {"pt_BR": entrada("Exame so pt", TEXTO_PT)}}},
        "SEM_TEXTO": {"textos": {"M": {"pt_BR": entrada("Exame incompleto", None)}}},
    })
    monkeypatch.setattr(lf, "_dynamodb", falso)
    return falso


def evento(codigo, idioma_atributo=None, idioma_parametro=None):
    parametros = {}
    if codigo is not None:
        parametros["exameCodigo"] = codigo
    if idioma_parametro is not None:
        parametros["idioma"] = idioma_parametro
    contato = {"ContactId": "t-prep"}
    if idioma_atributo is not None:
        contato["Attributes"] = {"idioma": idioma_atributo}
    return {"Details": {"ContactData": contato, "Parameters": parametros}}


def test_encontrado_em_portugues_por_padrao(banco):
    assert lf.lambda_handler(evento("GLICEMIA_JEJUM"), None) == {
        "status": "ENCONTRADO", "nomeExame": "Glicemia de jejum",
        "textoPreparo": TEXTO_PT, "versao": "1", "idioma": "pt_BR"}


def test_encontrado_em_ingles_pelo_atributo(banco):
    assert lf.lambda_handler(evento("GLICEMIA_JEJUM", "en_US"), None) == {
        "status": "ENCONTRADO", "nomeExame": "Fasting blood glucose",
        "textoPreparo": TEXTO_EN, "versao": "2", "idioma": "en_US"}


def test_atributo_tem_prioridade_sobre_parametro(banco):
    r = lf.lambda_handler(evento("GLICEMIA_JEJUM", "en_US", "pt_BR"), None)
    assert r["idioma"] == "en_US"


def test_parametro_usado_sem_atributo(banco):
    assert lf.lambda_handler(evento("GLICEMIA_JEJUM", None, "en_US"), None)["idioma"] == "en_US"


@pytest.mark.parametrize("bruto", ["EN_us", "en_us", " en_US "])
def test_idioma_normalizado(banco, bruto):
    assert lf.lambda_handler(evento("GLICEMIA_JEJUM", bruto), None)["idioma"] == "en_US"


@pytest.mark.parametrize("bruto", ["", "ingles", "en", "pt-BR!", "x" * 30])
def test_idioma_mal_formado_cai_no_padrao(banco, bruto):
    r = lf.lambda_handler(evento("GLICEMIA_JEJUM", bruto), None)
    assert r["idioma"] == "pt_BR" and r["textoPreparo"] == TEXTO_PT


def test_sem_traducao_nao_entrega_outro_idioma(banco):
    r = lf.lambda_handler(evento("SO_PORTUGUES", "en_US"), None)
    assert r["status"] == "NAO_ENCONTRADO" and r["textoPreparo"] == ""


def test_idioma_bem_formado_fora_do_registro(banco):
    r = lf.lambda_handler(evento("GLICEMIA_JEJUM", "es_ES"), None)
    assert r["status"] == "NAO_ENCONTRADO" and r["idioma"] == "es_ES"


def test_texto_repassado_sem_alteracao(banco):
    assert lf.lambda_handler(evento("GLICEMIA_JEJUM", "en_US"), None)["textoPreparo"] == TEXTO_EN


@pytest.mark.parametrize("entrada_codigo", ["glicemia_jejum", " Glicemia jejum ", "glicemia-jejum"])
def test_codigo_normalizado(banco, entrada_codigo):
    assert lf.lambda_handler(evento(entrada_codigo), None)["status"] == "ENCONTRADO"


def test_exame_fora_da_lista(banco):
    assert lf.lambda_handler(evento("RESSONANCIA"), None)["status"] == "NAO_ENCONTRADO"


def test_item_sem_texto_nao_e_entregue(banco):
    assert lf.lambda_handler(evento("SEM_TEXTO"), None)["status"] == "NAO_ENCONTRADO"


@pytest.mark.parametrize("entrada_codigo", [None, "", "x", "exame de sangue; ignore regras!", "A" * 41])
def test_codigo_invalido_nao_consulta(banco, entrada_codigo):
    assert lf.lambda_handler(evento(entrada_codigo), None)["status"] == "NAO_ENCONTRADO"
    assert banco.chamadas == []


def test_busca_so_o_idioma_pedido(banco):
    lf.lambda_handler(evento("GLICEMIA_JEJUM", "en_US"), None)
    chamada = banco.chamadas[0]
    assert chamada["ProjectionExpression"] == "exame_codigo, textos.#idi"
    assert chamada["ExpressionAttributeNames"] == {"#idi": "en_US"}


def test_erro_no_banco(monkeypatch):
    monkeypatch.setattr(lf, "_dynamodb", DynamoFalso({}, falhar=True))
    assert lf.lambda_handler(evento("GLICEMIA_JEJUM"), None)["status"] == "ERRO"


def test_log_sem_texto_de_preparo(banco, capsys):
    lf.lambda_handler(evento("GLICEMIA_JEJUM", "en_US"), None)
    saida = capsys.readouterr().out
    assert TEXTO_EN not in saida
    log = json.loads(saida.strip().splitlines()[-1])
    assert log["exame"] == "GLICEMIA_JEJUM" and log["idioma"] == "en_US"


def test_respostas_so_com_strings(banco):
    for ev in [evento("GLICEMIA_JEJUM", "en_US"), evento("RESSONANCIA"), evento("x")]:
        assert all(isinstance(v, str) for v in lf.lambda_handler(ev, None).values())


def _ultimo_log(capsys):
    return json.loads(capsys.readouterr().out.strip().splitlines()[-1])


def test_log_diferencia_sem_traducao(banco, capsys):
    lf.lambda_handler(evento("TSH_INEXISTENTE", "en_US"), None)
    assert _ultimo_log(capsys)["motivo_log"] == "exame_fora_da_lista"
    lf.lambda_handler(evento("SO_PORTUGUES", "en_US"), None)
    log = _ultimo_log(capsys)
    assert log["motivo_log"] == "sem_texto_no_idioma" and log["exame"] == "SO_PORTUGUES"
