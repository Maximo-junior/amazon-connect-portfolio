import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lambda_function as lf  # noqa: E402

CHAVE = b"chave-de-teste-ficticia"
TEL_CARLOS = "+5527900001001"  # numero ficticio


class DynamoFalso:
    """Imita as duas chamadas que a funcao usa, sem acessar a AWS."""

    def __init__(self, pacientes, falhar=False):
        self.pacientes = pacientes
        self.falhar = falhar
        self.chamadas = []

    def query(self, **kwargs):
        self.chamadas.append(("query", kwargs))
        if self.falhar:
            raise TimeoutError("simulado")
        h = kwargs["ExpressionAttributeValues"][":h"]["S"]
        itens = [
            {"paciente_id": {"S": p["id"]}, "nome": {"S": p["nome"]}}
            for p in self.pacientes
            if p.get("hmac") == h
        ]
        return {"Items": itens[: kwargs.get("Limit", 10)]}

    def get_item(self, **kwargs):
        self.chamadas.append(("get_item", kwargs))
        if self.falhar:
            raise TimeoutError("simulado")
        pid = kwargs["Key"]["paciente_id"]["S"]
        for p in self.pacientes:
            if p["id"] == pid:
                return {"Item": {"paciente_id": {"S": p["id"]}, "nome": {"S": p["nome"]}}}
        return {}


def _hmac(tel):
    return lf.calcular_hmac(lf.normalizar_telefone(tel), CHAVE)


@pytest.fixture
def banco(monkeypatch):
    pacientes = [
        {"id": "1001", "nome": "Carlos Eduardo", "hmac": _hmac(TEL_CARLOS)},
        {"id": "1002", "nome": "Mariana Souza"},
        {"id": "1003", "nome": "Beatriz Lima", "hmac": _hmac("+5527900009999")},
        {"id": "1004", "nome": "Javier Morales", "hmac": _hmac("+5527900009999")},
    ]
    falso = DynamoFalso(pacientes)
    monkeypatch.setattr(lf, "_dynamodb", falso)
    monkeypatch.setattr(lf, "_chave_hmac", CHAVE)
    return falso


def evento_whatsapp(tel, codigo=None):
    params = {"codigoPaciente": codigo} if codigo else {}
    return {"Details": {"ContactData": {"ContactId": "t-wpp",
            "CustomerEndpoint": {"Type": "TELEPHONE_NUMBER", "Address": tel}},
            "Parameters": params}}


def evento_chat_web(codigo):
    return {"Details": {"ContactData": {"ContactId": "t-web", "CustomerEndpoint": None},
            "Parameters": {"codigoPaciente": codigo}}}


# --- funcoes puras ---

@pytest.mark.parametrize("entrada,esperado", [
    ("+5527900001001", "+5527900001001"),
    ("+55 (27) 90000-1001", "+5527900001001"),
    ("5527900001001", "+5527900001001"),
    ("", None),
    (None, None),
    ("123", None),
    ("+1234567890123456", None),
])
def test_normalizar_telefone(entrada, esperado):
    assert lf.normalizar_telefone(entrada) == esperado


def test_hmac_e_deterministico_e_depende_da_chave():
    a = lf.calcular_hmac("+5527900001001", CHAVE)
    assert a == lf.calcular_hmac("+5527900001001", CHAVE)
    assert a != lf.calcular_hmac("+5527900001001", b"outra-chave")
    assert len(a) == 64 and "5527900001001" not in a


@pytest.mark.parametrize("nome,esperado", [
    ("Carlos Eduardo", "Carlos"), ("  Mariana   Souza ", "Mariana"), ("", ""), (None, ""),
])
def test_primeiro_nome(nome, esperado):
    assert lf.primeiro_nome(nome) == esperado


# --- WhatsApp (telefone do contexto) ---

def test_whatsapp_encontrado(banco):
    r = lf.lambda_handler(evento_whatsapp(TEL_CARLOS), None)
    assert r == {"status": "ENCONTRADO", "pacienteId": "1001", "primeiroNome": "Carlos"}


def test_whatsapp_formato_diferente_do_mesmo_numero(banco):
    r = lf.lambda_handler(evento_whatsapp("+55 (27) 90000-1001"), None)
    assert r["pacienteId"] == "1001"


def test_whatsapp_sem_cadastro(banco):
    r = lf.lambda_handler(evento_whatsapp("+5527911112222"), None)
    assert r == {"status": "NAO_ENCONTRADO", "pacienteId": "", "primeiroNome": ""}


def test_whatsapp_telefone_compartilhado_nao_escolhe_ninguem(banco):
    r = lf.lambda_handler(evento_whatsapp("+5527900009999"), None)
    assert r["status"] == "NAO_ENCONTRADO"


def test_whatsapp_ignora_codigo_digitado(banco):
    # injecao: no WhatsApp de um numero desconhecido, tenta consultar o 1002
    r = lf.lambda_handler(evento_whatsapp("+5527911112222", codigo="1002"), None)
    assert r["status"] == "NAO_ENCONTRADO"
    assert all(nome == "query" for nome, _ in banco.chamadas)


def test_whatsapp_endereco_invalido_nao_consulta_banco(banco):
    r = lf.lambda_handler(evento_whatsapp("abc"), None)
    assert r["status"] == "NAO_ENCONTRADO"
    assert banco.chamadas == []


# --- Chat web (codigo informado) ---

def test_chat_web_encontrado(banco):
    r = lf.lambda_handler(evento_chat_web("1002"), None)
    assert r == {"status": "ENCONTRADO", "pacienteId": "1002", "primeiroNome": "Mariana"}


def test_chat_web_nao_encontrado(banco):
    assert lf.lambda_handler(evento_chat_web("9999"), None)["status"] == "NAO_ENCONTRADO"


@pytest.mark.parametrize("codigo", ["", "12", "12345678901", "10a1", "1001 OR 1=1", " "])
def test_chat_web_codigo_invalido_nao_consulta_banco(banco, codigo):
    r = lf.lambda_handler(evento_chat_web(codigo), None)
    assert r["status"] == "NAO_ENCONTRADO"
    assert banco.chamadas == []


def test_chat_web_busca_so_campos_necessarios(banco):
    lf.lambda_handler(evento_chat_web("1001"), None)
    _, kwargs = banco.chamadas[0]
    assert kwargs["ProjectionExpression"] == "paciente_id, nome"


# --- falhas e contrato ---

def test_erro_no_banco_vira_status_erro(monkeypatch):
    monkeypatch.setattr(lf, "_dynamodb", DynamoFalso([], falhar=True))
    monkeypatch.setattr(lf, "_chave_hmac", CHAVE)
    assert lf.lambda_handler(evento_chat_web("1001"), None)["status"] == "ERRO"


def test_evento_vazio_nao_quebra(banco):
    assert lf.lambda_handler({}, None)["status"] == "NAO_ENCONTRADO"
    assert lf.lambda_handler(None, None)["status"] == "NAO_ENCONTRADO"


def test_saida_so_strings(banco):
    r = lf.lambda_handler(evento_whatsapp(TEL_CARLOS), None)
    assert set(r) == {"status", "pacienteId", "primeiroNome"}
    assert all(isinstance(v, str) for v in r.values())


def test_log_nao_tem_dado_pessoal(banco, capsys):
    lf.lambda_handler(evento_whatsapp(TEL_CARLOS), None)
    lf.lambda_handler(evento_chat_web("1002"), None)
    saida = capsys.readouterr().out
    for proibido in ["5527900001001", "Carlos", "Mariana", "Souza", _hmac(TEL_CARLOS)]:
        assert proibido not in saida
    linhas = [json.loads(l) for l in saida.strip().splitlines()]
    assert {l["metodo"] for l in linhas} == {"telefone", "codigo"}
