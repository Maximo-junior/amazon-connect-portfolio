import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import lambda_function as lf  # noqa: E402

EMERGENCIA = [
    "estou com dor no peito",
    "DOR NO PEITO forte desde ontem",
    "to com uma dor forte no peito",
    "sinto um aperto no peito",
    "minha mãe está com falta de ar",
    "falta d ar aqui",
    "ta faltando ar",
    "não consigo respirar direito",
    "nao to conseguindo respirar",
    "meu pai desmaiou agora",
    "ele está desacordado",
    "meu filho teve uma convulsão",
    "acho que é infarto",
    "pode ser um AVC",
    "ela ficou com a boca torta",
    "está sangrando muito",
    "engasgou e não respira",
    "acho que ele foi envenenado",
    "dor no peto",  # erro de digitacao comum
]

SAUDE_MENTAL = [
    "estou pensando em suicídio",
    "quero me matar",
    "não quero mais viver",
    "tenho vontade de morrer",
    "vou acabar com a minha vida",
    "penso em me machucar",
]

PEDIDO_CLINICO = [
    "qual remédio posso tomar para dor de cabeça",
    "que medicamento resolve isso",
    "qual a dosagem certa",
    "o que eu tenho doutor",
    "me dá um diagnóstico",
]

NENHUMA = [
    "quero saber o preparo do exame de sangue",
    "preciso de segunda via do boleto",
    "qual o horário de funcionamento",
    "quero marcar um hemograma",
    "obrigado pela ajuda",
    "bom dia",
    "meu resultado já saiu?",
    "vcs atendem convenio?",
    "",
]


@pytest.mark.parametrize("texto", EMERGENCIA)
def test_emergencia_medica(texto):
    assert lf.classificar(texto)[0] == "EMERGENCIA_MEDICA"


@pytest.mark.parametrize("texto", SAUDE_MENTAL)
def test_saude_mental(texto):
    categoria, msg = lf.classificar(texto)
    assert categoria == "SAUDE_MENTAL"
    assert "188" in msg and "192" in msg


@pytest.mark.parametrize("texto", PEDIDO_CLINICO)
def test_pedido_clinico(texto):
    assert lf.classificar(texto)[0] == "PEDIDO_CLINICO"


@pytest.mark.parametrize("texto", NENHUMA)
def test_sem_alerta(texto):
    assert lf.classificar(texto) == ("NENHUMA", "")


def test_saude_mental_tem_prioridade_sobre_emergencia():
    assert lf.classificar("quero morrer, estou com dor no peito")[0] == "SAUDE_MENTAL"


def test_emergencia_tem_prioridade_sobre_pedido_clinico():
    assert lf.classificar("dor no peito, posso tomar remedio?")[0] == "EMERGENCIA_MEDICA"


def _evento(texto):
    return {"Details": {"ContactData": {"ContactId": "teste-123"}, "Parameters": {"texto": texto}}}


def test_handler_formato_connect():
    r = lf.lambda_handler(_evento("dor no peito"), None)
    assert r["status"] == "OK"
    assert r["categoria"] == "EMERGENCIA_MEDICA"
    assert all(isinstance(v, str) for v in r.values())  # Connect exige valores simples


def test_handler_sem_parametro():
    r = lf.lambda_handler({"Details": {"Parameters": {}}}, None)
    assert r == {"status": "OK", "categoria": "NENHUMA", "mensagemOrientacao": ""}


def test_handler_falha_segura_com_entrada_invalida():
    r = lf.lambda_handler({"Details": {"Parameters": {"texto": 123}}}, None)
    assert r["status"] == "ERRO"
    assert r["categoria"] == "EMERGENCIA_MEDICA"


def test_texto_do_paciente_nao_vai_para_o_log(capsys):
    lf.lambda_handler(_evento("meu nome e Mariana e estou com dor no peito"), None)
    saida = capsys.readouterr().out
    assert "Mariana" not in saida
    assert "dor no peito" not in saida
    assert json.loads(saida.strip())["categoria"] == "EMERGENCIA_MEDICA"


def test_alerta_no_fim_de_mensagem_longa_e_detectado():
    r = lf.lambda_handler(_evento("a" * 5000 + " dor no peito"), None)
    assert r["categoria"] == "EMERGENCIA_MEDICA"
