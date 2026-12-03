import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lambda_function as lf  # noqa: E402


class ConditionalCheckFailedException(Exception):
    response = {"Error": {"Code": "ConditionalCheckFailedException"}}


class TabelaFalsa:
    """Imita put_item com a mesma condicao da funcao real."""

    def __init__(self, falhar=None):
        self.itens = {}
        self.falhar = falhar
        self.chamadas = []

    def put_item(self, Item, ConditionExpression=None, ExpressionAttributeValues=None):
        self.chamadas.append({"Item": Item, "ConditionExpression": ConditionExpression})
        if self.falhar:
            raise self.falhar
        chave = (Item["contact_id"], Item["tipo"])
        existente = self.itens.get(chave)
        if existente is not None and existente["valida"] is not False:
            raise ConditionalCheckFailedException()
        self.itens[chave] = Item


@pytest.fixture
def tabela(monkeypatch):
    falsa = TabelaFalsa()
    monkeypatch.setattr(lf, "table", falsa)
    return falsa


def evento(tipo="CSAT", nota="5", contact_id="c-1", atributos=None, subtipo=None):
    contato = {"ContactId": contact_id, "Channel": "CHAT", "Attributes": atributos or {}}
    if subtipo:
        contato["SegmentAttributes"] = {"connect:Subtype": {"ValueString": subtipo}}
    return {"Details": {"ContactData": contato, "Parameters": {"tipo": tipo, "nota": nota}}}


# --- compatibilidade com o P10 (mesmas respostas em status_pesquisa) ---

def test_p10_csat_valida(tabela):
    r = lf.lambda_handler(evento("CSAT", "5"), None)
    assert r["status_pesquisa"] == "REGISTRADO" and r["tipo"] == "CSAT"


def test_p10_tipo_invalido(tabela):
    r = lf.lambda_handler(evento("CES", "5"), None)
    assert r["status_pesquisa"] == "TIPO_INVALIDO"
    assert tabela.chamadas == []


def test_p10_nota_fora_da_faixa_grava_invalida(tabela):
    r = lf.lambda_handler(evento("CSAT", "9"), None)
    assert r["status_pesquisa"] == "INVALIDO"
    item = tabela.itens[("c-1", "CSAT")]
    assert item["valida"] is False and "nota" not in item


def test_p10_extrai_numero_do_texto(tabela):
    lf.lambda_handler(evento("NPS", "acho que 9, gostei muito"), None)
    item = tabela.itens[("c-1", "NPS")]
    assert item["nota"] == 9 and item["categoria_nps"] == "PROMOTOR"


@pytest.mark.parametrize("nota,categoria", [(10, "PROMOTOR"), (9, "PROMOTOR"), (8, "NEUTRO"),
                                            (7, "NEUTRO"), (6, "DETRATOR"), (0, "DETRATOR")])
def test_categoria_nps(nota, categoria):
    assert lf.categoria_nps(nota) == categoria


def test_csat_e_nps_do_mesmo_contato_convivem(tabela):
    lf.lambda_handler(evento("CSAT", "5"), None)
    lf.lambda_handler(evento("NPS", "10"), None)
    assert set(tabela.itens) == {("c-1", "CSAT"), ("c-1", "NPS")}


# --- contrato do P11 ---

def test_p11_status_registrado(tabela):
    assert lf.lambda_handler(evento("CSAT", "4"), None)["status"] == "REGISTRADO"


def test_p11_segunda_nota_nao_sobrescreve(tabela):
    lf.lambda_handler(evento("CSAT", "5"), None)
    r = lf.lambda_handler(evento("CSAT", "1"), None)
    assert r["status"] == "JA_REGISTRADO"
    assert tabela.itens[("c-1", "CSAT")]["nota"] == 5


def test_p11_resposta_invalida_pode_ser_corrigida(tabela):
    assert lf.lambda_handler(evento("CSAT", "nao sei"), None)["status"] == "INVALIDO"
    assert lf.lambda_handler(evento("CSAT", "4"), None)["status"] == "REGISTRADO"
    assert tabela.itens[("c-1", "CSAT")]["nota"] == 4


def test_p11_tipo_invalido(tabela):
    assert lf.lambda_handler(evento("XYZ", "5"), None)["status"] == "INVALIDO"


def test_escrita_e_condicional(tabela):
    lf.lambda_handler(evento(), None)
    assert tabela.chamadas[0]["ConditionExpression"] == \
        "attribute_not_exists(contact_id) OR valida = :falso"


def test_sem_contact_id_nao_grava(tabela):
    r = lf.lambda_handler(evento(contact_id=""), None)
    assert r["status"] == "INVALIDO" and tabela.chamadas == []


# --- paciente e canal ---

def test_paciente_pelo_atributo_do_p11(tabela):
    lf.lambda_handler(evento(atributos={"pacienteId": "1002"}), None)
    assert tabela.itens[("c-1", "CSAT")]["paciente_id"] == "1002"


def test_paciente_pelo_atributo_do_p10(tabela):
    lf.lambda_handler(evento(atributos={"paciente_id": "1003"}), None)
    assert tabela.itens[("c-1", "CSAT")]["paciente_id"] == "1003"


def test_p11_tem_prioridade(tabela):
    lf.lambda_handler(evento(atributos={"pacienteId": "1002", "paciente_id": "1003"}), None)
    assert tabela.itens[("c-1", "CSAT")]["paciente_id"] == "1002"


def test_visitante(tabela):
    lf.lambda_handler(evento(), None)
    assert tabela.itens[("c-1", "CSAT")]["paciente_id"] == "VISITANTE"


def test_canal_whatsapp(tabela):
    lf.lambda_handler(evento(subtipo="connect:WhatsApp"), None)
    assert tabela.itens[("c-1", "CSAT")]["canal"] == "WHATSAPP"


# --- falhas e log ---

def test_erro_no_banco(monkeypatch):
    monkeypatch.setattr(lf, "table", TabelaFalsa(falhar=TimeoutError()))
    r = lf.lambda_handler(evento(), None)
    assert r["status"] == "ERRO" and r["status_pesquisa"] == "ERRO"


def test_evento_vazio():
    assert lf.lambda_handler(None, None)["status"] == "INVALIDO"


def test_log_sem_texto_livre(tabela, capsys):
    lf.lambda_handler(evento("NPS", "nota 8 porque a atendente Ana foi otima"), None)
    saida = capsys.readouterr().out
    assert "Ana" not in saida and "atendente" not in saida
    assert json.loads(saida.strip())["status"] == "REGISTRADO"


def test_saida_so_strings(tabela):
    r = lf.lambda_handler(evento(), None)
    assert set(r) == {"status", "status_pesquisa", "tipo"}
    assert all(isinstance(v, str) for v in r.values())
