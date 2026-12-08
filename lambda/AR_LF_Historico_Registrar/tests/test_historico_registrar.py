import json
import os
import sys
from datetime import datetime, timezone

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lambda_function as lf  # noqa: E402

AGORA = datetime(2026, 12, 2, 18, 0, 0, tzinfo=timezone.utc).timestamp()


class ConditionalCheckFailedException(Exception):
    pass


class DynamoFalso:
    def __init__(self, falhar=None):
        self.falhar = falhar
        self.itens = []

    def put_item(self, **kw):
        if self.falhar:
            raise self.falhar
        self.itens.append(kw)
        return {}


@pytest.fixture
def banco(monkeypatch):
    monkeypatch.setattr(lf, "_agora", lambda: AGORA)
    falso = DynamoFalso()
    monkeypatch.setattr(lf, "_dynamodb", falso)
    return falso


def evento(paciente="1001", motivo="AGENDAMENTO", desfecho="RESOLVIDO_IA",
           channel="CHAT", subtipo=None, canal_param=None):
    dados = {"ContactId": "c-123", "Channel": channel,
             "Attributes": {"pacienteId": paciente} if paciente is not None else {}}
    if subtipo:
        dados["SegmentAttributes"] = {"connect:Subtype": {"ValueString": subtipo}}
    params = {"motivo": motivo, "desfecho": desfecho}
    if canal_param:
        params["canal"] = canal_param
    return {"Details": {"ContactData": dados, "Parameters": params}}


def test_registra_chat_web(banco):
    assert lf.lambda_handler(evento(), None) == {"status": "REGISTRADO"}
    item = banco.itens[0]["Item"]
    assert item["paciente_id"]["S"] == "1001"
    assert item["canal"]["S"] == "CHAT"
    assert item["registrado_em"]["S"] == "2026-12-02T18:00:00Z"
    assert int(item["expira_em"]["N"]) == int(AGORA) + 48 * 3600


def test_whatsapp_pelo_subtipo(banco):
    lf.lambda_handler(evento(subtipo="connect:WhatsApp"), None)
    assert banco.itens[0]["Item"]["canal"]["S"] == "WHATSAPP"


def test_canal_do_contato_vence_o_parametro(banco):
    lf.lambda_handler(evento(subtipo="connect:WhatsApp", canal_param="CHAT"), None)
    assert banco.itens[0]["Item"]["canal"]["S"] == "WHATSAPP"


def test_parametro_de_canal_so_sem_informacao_do_contato(banco):
    lf.lambda_handler(evento(channel=None, canal_param="whatsapp"), None)
    assert banco.itens[0]["Item"]["canal"]["S"] == "WHATSAPP"


def test_sem_paciente_nao_grava(banco):
    assert lf.lambda_handler(evento(paciente=None), None) == {"status": "IGNORADO"}
    assert lf.lambda_handler(evento(paciente="abc"), None) == {"status": "IGNORADO"}
    assert banco.itens == []


@pytest.mark.parametrize("motivo", sorted(lf.MOTIVOS))
def test_motivos_validos(banco, motivo):
    lf.lambda_handler(evento(motivo=motivo.lower()), None)
    assert banco.itens[-1]["Item"]["motivo"]["S"] == motivo


def test_motivo_desconhecido_vira_outro(banco):
    lf.lambda_handler(evento(motivo="quero falar do meu exame de sangue"), None)
    assert banco.itens[0]["Item"]["motivo"]["S"] == "OUTRO"


@pytest.mark.parametrize("desfecho", ["", "QUALQUER", "resolvido"])
def test_desfecho_invalido_nao_grava(banco, desfecho):
    assert lf.lambda_handler(evento(desfecho=desfecho), None) == {"status": "INVALIDO"}
    assert banco.itens == []


def test_canal_desconhecido_nao_grava(banco):
    assert lf.lambda_handler(evento(channel="VOICE"), None) == {"status": "INVALIDO"}


def test_mesma_lista_de_motivos_da_consultar():
    caminho = os.path.join(os.path.dirname(__file__), "..", "..", "AR_LF_Historico_Consultar",
                           "lambda_function.py")
    if not os.path.exists(caminho):
        pytest.skip("Consultar nao encontrada")
    texto = open(caminho, encoding="utf-8").read()
    for motivo in lf.MOTIVOS:
        assert f'"{motivo}"' in texto


def test_nunca_sobrescreve(banco):
    lf.lambda_handler(evento(), None)
    assert banco.itens[0]["ConditionExpression"] == "attribute_not_exists(registrado_em)"


def test_ja_registrado(monkeypatch):
    monkeypatch.setattr(lf, "_agora", lambda: AGORA)
    monkeypatch.setattr(lf, "_dynamodb", DynamoFalso(falhar=ConditionalCheckFailedException()))
    assert lf.lambda_handler(evento(), None) == {"status": "JA_REGISTRADO"}


def test_erro_no_banco(monkeypatch):
    monkeypatch.setattr(lf, "_agora", lambda: AGORA)
    monkeypatch.setattr(lf, "_dynamodb", DynamoFalso(falhar=TimeoutError()))
    assert lf.lambda_handler(evento(), None) == {"status": "ERRO"}


def test_item_so_tem_campos_do_modelo(banco):
    lf.lambda_handler(evento(), None)
    assert set(banco.itens[0]["Item"]) == {"paciente_id", "registrado_em", "contact_id",
                                           "canal", "motivo", "desfecho", "expira_em"}


def test_log_sem_paciente(banco, capsys):
    lf.lambda_handler(evento(paciente="1001"), None)
    saida = capsys.readouterr().out
    assert "1001" not in saida
    assert json.loads(saida.strip())["status"] == "REGISTRADO"


def test_evento_vazio(banco):
    assert lf.lambda_handler(None, None) == {"status": "IGNORADO"}
