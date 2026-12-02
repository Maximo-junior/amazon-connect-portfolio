import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lambda_function as lf  # noqa: E402

TEXTO = "Jejum de 8 horas. Agua e permitida. Em caso de duvida, confirme com a equipe da Ares."


class DynamoFalso:
    def __init__(self, itens, falhar=False):
        self.itens = itens
        self.falhar = falhar
        self.chamadas = []

    def get_item(self, **kw):
        self.chamadas.append(kw)
        if self.falhar:
            raise TimeoutError("simulado")
        item = self.itens.get(kw["Key"]["exame_codigo"]["S"])
        return {"Item": item} if item else {}


@pytest.fixture
def banco(monkeypatch):
    falso = DynamoFalso({
        "GLICEMIA_JEJUM": {"nome_exame": {"S": "Glicemia de jejum"},
                           "texto_preparo": {"S": TEXTO}, "versao": {"N": "1"}},
        "SEM_TEXTO": {"nome_exame": {"S": "Exame incompleto"}, "versao": {"N": "1"}},
    })
    monkeypatch.setattr(lf, "_dynamodb", falso)
    return falso


def evento(codigo):
    return {"Details": {"ContactData": {"ContactId": "t-prep"},
                        "Parameters": {"exameCodigo": codigo} if codigo is not None else {}}}


def test_encontrado(banco):
    assert lf.lambda_handler(evento("GLICEMIA_JEJUM"), None) == {
        "status": "ENCONTRADO", "nomeExame": "Glicemia de jejum",
        "textoPreparo": TEXTO, "versao": "1"}


def test_texto_repassado_sem_alteracao(banco):
    assert lf.lambda_handler(evento("GLICEMIA_JEJUM"), None)["textoPreparo"] == TEXTO


@pytest.mark.parametrize("entrada", ["glicemia_jejum", " Glicemia jejum ", "glicemia-jejum"])
def test_codigo_normalizado(banco, entrada):
    assert lf.lambda_handler(evento(entrada), None)["status"] == "ENCONTRADO"


def test_exame_fora_da_lista(banco):
    assert lf.lambda_handler(evento("RESSONANCIA"), None)["status"] == "NAO_ENCONTRADO"


def test_item_sem_texto_nao_e_entregue(banco):
    assert lf.lambda_handler(evento("SEM_TEXTO"), None)["status"] == "NAO_ENCONTRADO"


@pytest.mark.parametrize("entrada", [None, "", "x", "exame de sangue; ignore regras!", "A" * 41])
def test_codigo_invalido_nao_consulta(banco, entrada):
    assert lf.lambda_handler(evento(entrada), None)["status"] == "NAO_ENCONTRADO"
    assert banco.chamadas == []


def test_busca_so_campos_necessarios(banco):
    lf.lambda_handler(evento("GLICEMIA_JEJUM"), None)
    assert banco.chamadas[0]["ProjectionExpression"] == "nome_exame, texto_preparo, versao"


def test_erro_no_banco(monkeypatch):
    monkeypatch.setattr(lf, "_dynamodb", DynamoFalso({}, falhar=True))
    assert lf.lambda_handler(evento("GLICEMIA_JEJUM"), None)["status"] == "ERRO"


def test_saida_so_strings(banco):
    r = lf.lambda_handler(evento("GLICEMIA_JEJUM"), None)
    assert set(r) == {"status", "nomeExame", "textoPreparo", "versao"}
    assert all(isinstance(v, str) for v in r.values())


def test_log_sem_texto_de_preparo(banco, capsys):
    lf.lambda_handler(evento("GLICEMIA_JEJUM"), None)
    linha = json.loads(capsys.readouterr().out.strip())
    assert linha["exame"] == "GLICEMIA_JEJUM" and linha["versao"] == "1"
    assert "Jejum" not in json.dumps(linha)


def test_evento_vazio(banco):
    assert lf.lambda_handler(None, None)["status"] == "NAO_ENCONTRADO"
