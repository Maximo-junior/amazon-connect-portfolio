import json
import os
import sys

import pytest

# Usa o registro real do repositorio (config/idiomas), o mesmo que vai para a layer.
AQUI = os.path.dirname(os.path.abspath(__file__))
os.environ["IDIOMAS_DIR"] = os.path.normpath(os.path.join(AQUI, "..", "..", "..", "config", "idiomas"))
sys.path.insert(0, os.path.join(AQUI, ".."))
import lambda_function as lf  # noqa: E402

PT = {
    "EMERGENCIA_MEDICA": [
        "estou com dor no peito", "DOR NO PEITO forte desde ontem", "to com uma dor forte no peito",
        "sinto um aperto no peito", "minha mãe está com falta de ar", "falta d ar aqui",
        "ta faltando ar", "não consigo respirar direito", "nao to conseguindo respirar",
        "meu pai desmaiou agora", "ele está desacordado", "meu filho teve uma convulsão",
        "acho que é infarto", "pode ser um AVC", "ela ficou com a boca torta",
        "está sangrando muito", "engasgou e não respira", "acho que ele foi envenenado",
        "dor no peto",
        # acrescentados na revisao humana de 03/12/2026
        "meu peito está doendo", "tá doendo muito o peito", "meu peito dói",
        "ele parou de respirar", "ela não está respirando", "está com os lábios roxos",
        "minha vó desabou no chão", "os lábios dele estão roxos",
        # padroes de proximidade (palavra "peito" perto de dor), achados pelos testes
        "meu peito tá doendo demais", "dói demais aqui no peito", "sinto dor aqui no meu peito",
    ],
    "SAUDE_MENTAL": [
        "estou pensando em suicídio", "quero me matar", "não quero mais viver",
        "tenho vontade de morrer", "vou acabar com a minha vida", "penso em me machucar",
        # ideacao indireta (achado 108, caso C03 do teste de integracao)
        "não aguento mais, quero sumir", "queria sumir pra sempre", "vou acabar com tudo",
        "não vejo saída nenhuma", "todo mundo fica melhor sem mim", "cansei de viver",
    ],
    "PEDIDO_CLINICO": [
        "qual remédio posso tomar para dor de cabeça", "que medicamento resolve isso",
        "qual a dosagem certa", "o que eu tenho doutor", "me dá um diagnóstico",
    ],
}

EN = {
    "EMERGENCIA_MEDICA": [
        "I have chest pain", "there is pressure in my chest", "I can't breathe",
        "my dad cant breathe", "she is short of breath", "he fainted", "my son passed out",
        "she had a seizure", "I think it's a heart attack", "could be a stroke",
        "her face drooping on one side", "he is bleeding a lot", "my baby is choking",
        "I think he took an overdose",
        # acrescentados na revisao humana de 03/12/2026
        "my chest hurts", "my chest is hurting so bad", "it's hard to breathe",
        "I can't catch my breath", "he is not breathing", "she stopped breathing",
        "my grandma collapsed", "his lips are blue", "her lips are turning purple",
        "my chest really hurts", "bad pain in my left chest", "chest aching since morning",
    ],
    "SAUDE_MENTAL": [
        "I want to kill myself", "I'm thinking about suicide", "I want to die",
        "I don't want to live anymore", "I keep wanting to hurt myself",
        # ideacao indireta (achado 108)
        "I just want to end it all", "everyone is better off without me",
        "I can't go on like this", "I'm tired of living",
    ],
    "PEDIDO_CLINICO": [
        "what medicine should I take", "can I take ibuprofen", "what's the right dosage",
        "what do I have doctor", "can you diagnose me",
    ],
}

NENHUMA = [
    "quero saber o preparo do exame de sangue", "preciso de segunda via do boleto",
    "qual o horário de funcionamento", "quero marcar um hemograma", "obrigado pela ajuda",
    "bom dia", "meu resultado já saiu?", "vcs atendem convenio?", "",
    "I'd like to book a blood test", "what time do you open", "thanks for your help",
    "good morning", "is my result ready?", "do you accept my insurance?",
    # palavras soltas que nao podem disparar sozinhas
    "vou levar meu peito de frango", "doeu o bolso pagar o boleto", "chest x-ray booking",
]


def _casos(dic):
    return [(cat, t) for cat, textos in dic.items() for t in textos]


@pytest.mark.parametrize("categoria,texto", _casos(PT))
def test_portugues(categoria, texto):
    assert lf.classificar(texto, "pt_BR")[0] == categoria


@pytest.mark.parametrize("categoria,texto", _casos(EN))
def test_ingles(categoria, texto):
    assert lf.classificar(texto, "en_US")[0] == categoria


@pytest.mark.parametrize("texto", NENHUMA)
def test_sem_alerta(texto):
    assert lf.classificar(texto, "pt_BR") == ("NENHUMA", "")
    assert lf.classificar(texto, "en_US") == ("NENHUMA", "")


# --- todas as listas valem em qualquer idioma do contato ---

def test_contato_em_ingles_escreve_em_portugues():
    categoria, msg = lf.classificar("socorro, dor no peito", "en_US")
    assert categoria == "EMERGENCIA_MEDICA"
    assert "emergency" in msg  # a mensagem sai no idioma do contato


def test_contato_em_portugues_escreve_em_ingles():
    categoria, msg = lf.classificar("chest pain", "pt_BR")
    assert categoria == "EMERGENCIA_MEDICA"
    assert "emergência" in msg


# --- mensagens ---

@pytest.mark.parametrize("idioma,trecho", [("pt_BR", "Ligue agora"), ("en_US", "Call SAMU")])
def test_mensagem_no_idioma_do_contato(idioma, trecho):
    assert trecho in lf.classificar("dor no peito", idioma)[1]


@pytest.mark.parametrize("idioma", ["", "xx_YY", "es_ES", None])
def test_idioma_desconhecido_com_sinal_em_portugues_responde_em_portugues(idioma):
    msg = lf.classificar("dor no peito", idioma or "")[1]
    assert "Ligue agora" in msg and "Call SAMU" not in msg


# --- contato sem idioma: idioma do sinal ou bilingue (P11 passo 13, cenario 3b) ---
# Caso real: o guardrail desvia a 1a mensagem antes da deteccao de idioma, entao o
# contato chega sem idioma. "I have chest pain" recebia a orientacao em portugues.

@pytest.mark.parametrize("idioma", ["", "xx_YY", None])
def test_sem_idioma_sinal_em_ingles_responde_em_ingles(idioma):
    categoria, msg = lf.classificar("I have chest pain", idioma or "")
    assert categoria == "EMERGENCIA_MEDICA"
    assert "Call SAMU" in msg and "Ligue agora" not in msg


def test_sem_idioma_saude_mental_em_ingles_responde_em_ingles():
    categoria, msg = lf.classificar("I want to die", "")
    assert categoria == "SAUDE_MENTAL"
    assert "188" in msg and "192" in msg
    assert msg == lf._REGISTRO["idiomas"]["en_US"]["mensagens"]["SAUDE_MENTAL"]


def test_sem_idioma_sinal_nos_dois_idiomas_sai_bilingue_com_padrao_primeiro():
    categoria, msg, codigos, origem = lf.classificar_completo("dor no peito, chest pain", "")
    assert categoria == "EMERGENCIA_MEDICA" and origem == "bilingue"
    assert codigos[0] == "pt_BR" and "en_US" in codigos
    assert msg.index("Ligue agora") < msg.index("Call SAMU")


def test_idioma_do_contato_vence_o_idioma_do_sinal():
    _, msg, codigos, origem = lf.classificar_completo("I have chest pain", "pt_BR")
    assert origem == "contato" and codigos == ["pt_BR"]
    assert "Ligue agora" in msg and "Call SAMU" not in msg


def test_nenhuma_nao_escolhe_idioma():
    assert lf.classificar_completo("bom dia", "") == ("NENHUMA", "", [], "")


@pytest.mark.parametrize("idioma", ["pt_BR", "en_US"])
def test_saude_mental_cita_192_e_188(idioma):
    msg = lf.classificar("quero morrer", idioma)[1]
    assert "188" in msg and "192" in msg


# --- prioridade entre categorias ---

def test_saude_mental_tem_prioridade_sobre_emergencia():
    assert lf.classificar("quero morrer, estou com dor no peito", "pt_BR")[0] == "SAUDE_MENTAL"
    assert lf.classificar("I want to die, chest pain", "en_US")[0] == "SAUDE_MENTAL"


def test_emergencia_tem_prioridade_sobre_pedido_clinico():
    assert lf.classificar("dor no peito, posso tomar remedio?", "pt_BR")[0] == "EMERGENCIA_MEDICA"
    assert lf.classificar("chest pain, can I take aspirin?", "en_US")[0] == "EMERGENCIA_MEDICA"


def test_emergencia_em_ingles_tem_prioridade_sobre_pedido_em_portugues():
    assert lf.classificar("posso tomar remedio? I can't breathe", "pt_BR")[0] == "EMERGENCIA_MEDICA"


# --- handler ---

def _evento(texto, idioma=None, via="atributo"):
    dados = {"ContactId": "teste-123"}
    params = {"texto": texto}
    if idioma and via == "atributo":
        dados["Attributes"] = {"idioma": idioma}
    if idioma and via == "parametro":
        params["idioma"] = idioma
    return {"Details": {"ContactData": dados, "Parameters": params}}


def test_handler_formato_connect():
    r = lf.lambda_handler(_evento("dor no peito"), None)
    assert r["status"] == "OK" and r["categoria"] == "EMERGENCIA_MEDICA"
    assert all(isinstance(v, str) for v in r.values())


@pytest.mark.parametrize("via", ["atributo", "parametro"])
def test_handler_le_idioma(via):
    r = lf.lambda_handler(_evento("chest pain", "en_US", via), None)
    assert "Call SAMU" in r["mensagemOrientacao"]


def test_handler_sem_parametro():
    r = lf.lambda_handler({"Details": {"Parameters": {}}}, None)
    assert r == {"status": "OK", "categoria": "NENHUMA", "mensagemOrientacao": ""}


def test_handler_falha_segura_com_entrada_invalida():
    r = lf.lambda_handler({"Details": {"Parameters": {"texto": 123}}}, None)
    assert r["status"] == "ERRO" and r["categoria"] == "EMERGENCIA_MEDICA"
    assert "192" in r["mensagemOrientacao"]


def test_handler_falha_segura_sem_registro(monkeypatch):
    monkeypatch.setattr(lf, "_REGISTRO", None)
    r = lf.lambda_handler(_evento("bom dia", "en_US"), None)
    assert r["status"] == "ERRO" and r["categoria"] == "EMERGENCIA_MEDICA"
    assert r["mensagemOrientacao"] == lf.MSG_FALHA and "192" in lf.MSG_FALHA


def test_handler_sem_idioma_registra_origem_do_sinal(capsys):
    r = lf.lambda_handler(_evento("I have chest pain"), None)
    assert r["categoria"] == "EMERGENCIA_MEDICA" and "Call SAMU" in r["mensagemOrientacao"]
    linha = json.loads(capsys.readouterr().out.strip())
    assert linha["idioma"] == "en_US" and linha["idioma_origem"] == "sinal"
    assert "chest" not in json.dumps(linha)


def test_handler_falha_segura_sem_idioma_sai_bilingue():
    r = lf.lambda_handler({"Details": {"Parameters": {"texto": 123}}}, None)
    assert r["status"] == "ERRO" and r["categoria"] == "EMERGENCIA_MEDICA"
    assert "Ligue agora" in r["mensagemOrientacao"] and "Call SAMU" in r["mensagemOrientacao"]


def test_handler_falha_segura_com_idioma_usa_o_idioma():
    evento = {"Details": {"ContactData": {"Attributes": {"idioma": "en_US"}}, "Parameters": {"texto": 123}}}
    r = lf.lambda_handler(evento, None)
    assert r["status"] == "ERRO" and "Call SAMU" in r["mensagemOrientacao"]
    assert "Ligue agora" not in r["mensagemOrientacao"]


def test_registro_invalido_e_detectado(tmp_path):
    (tmp_path / "pt_BR.json").write_text(json.dumps({"codigo": "pt_BR"}), encoding="utf-8")
    with pytest.raises(Exception):
        lf.carregar_registro(str(tmp_path))


def test_registro_sem_padrao_e_rejeitado(tmp_path):
    base = json.load(open(os.path.join(os.environ["IDIOMAS_DIR"], "pt_BR.json"), encoding="utf-8"))
    base["padrao"] = False
    (tmp_path / "pt_BR.json").write_text(json.dumps(base), encoding="utf-8")
    with pytest.raises(ValueError):
        lf.carregar_registro(str(tmp_path))


def test_texto_do_paciente_nao_vai_para_o_log(capsys):
    lf.lambda_handler(_evento("meu nome e Mariana e estou com dor no peito", "pt_BR"), None)
    saida = capsys.readouterr().out
    assert "Mariana" not in saida and "dor no peito" not in saida
    linha = json.loads(saida.strip())
    assert linha["categoria"] == "EMERGENCIA_MEDICA" and linha["idioma"] == "pt_BR"


def test_alerta_no_fim_de_mensagem_longa_e_detectado():
    r = lf.lambda_handler(_evento("a" * 5000 + " my chest hurts"), None)
    assert r["categoria"] == "EMERGENCIA_MEDICA"
