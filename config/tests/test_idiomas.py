"""Valida o registro de idiomas (config/idiomas/*.json).

Garante que todo idioma tem a mesma estrutura, que existe exatamente um idioma
padrao, que os termos de alerta estao normalizados (como a Lambda de emergencia
compara) e que nenhum arquivo vai para o ar com revisao pendente.
"""
import glob
import json
import os
import re
import unicodedata

import pytest

PASTA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "idiomas")
ARQUIVOS = sorted(glob.glob(os.path.join(PASTA, "*.json")))
MENSAGENS = {"EMERGENCIA_MEDICA", "SAUDE_MENTAL", "PEDIDO_CLINICO", "PASSAGEM_HUMANO"}
LISTAS = {"SAUDE_MENTAL", "EMERGENCIA_MEDICA", "EMERGENCIA_MEDICA_PALAVRA", "PEDIDO_CLINICO"}
FECHO = {"pt_BR": "confirme com a equipe da Ares", "en_US": "check with the Ares team"}


def carregar(caminho):
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def normalizar(texto):
    sem_acento = unicodedata.normalize("NFKD", texto)
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", sem_acento.lower()).strip()


IDIOMAS = {os.path.basename(a)[:-5]: carregar(a) for a in ARQUIVOS}


def test_existem_pelo_menos_dois_idiomas():
    assert {"pt_BR", "en_US"} <= set(IDIOMAS)


def test_exatamente_um_padrao_e_ele_e_pt_br():
    padroes = [c for c, d in IDIOMAS.items() if d["padrao"] is True]
    assert padroes == ["pt_BR"]


@pytest.mark.parametrize("codigo", sorted(IDIOMAS))
def test_estrutura(codigo):
    d = IDIOMAS[codigo]
    assert d["codigo"] == codigo, "o nome do arquivo precisa ser igual ao campo codigo"
    assert re.fullmatch(r"[a-z]{2}_[A-Z]{2}", codigo)
    assert d["codigos_detector"] and all(re.fullmatch(r"[a-z]{2,3}(-[A-Za-z]+)?", c)
                                         for c in d["codigos_detector"])
    assert set(d["mensagens"]) == MENSAGENS
    assert all(isinstance(m, str) and m.strip() for m in d["mensagens"].values())
    assert set(d["sinais_alerta"]) == LISTAS
    for nome in ("SAUDE_MENTAL", "EMERGENCIA_MEDICA", "PEDIDO_CLINICO"):
        assert len(d["sinais_alerta"][nome]) >= 5, f"{codigo}: lista {nome} curta demais"


@pytest.mark.parametrize("codigo", sorted(IDIOMAS))
def test_termos_normalizados(codigo):
    # A Lambda compara contra o texto normalizado; termo com acento ou maiuscula nunca casaria.
    listas = IDIOMAS[codigo]["sinais_alerta"]
    for nome in ("SAUDE_MENTAL", "EMERGENCIA_MEDICA", "PEDIDO_CLINICO"):
        for termo in listas[nome]:
            assert termo == normalizar(termo), f"{codigo}/{nome}: '{termo}' nao esta normalizado"
    for padrao in listas["EMERGENCIA_MEDICA_PALAVRA"]:
        re.compile(padrao)


@pytest.mark.parametrize("codigo", sorted(IDIOMAS))
def test_mensagens_citam_os_servicos_brasileiros(codigo):
    m = IDIOMAS[codigo]["mensagens"]
    assert "192" in m["EMERGENCIA_MEDICA"]
    assert "192" in m["SAUDE_MENTAL"] and "188" in m["SAUDE_MENTAL"]


@pytest.mark.parametrize("codigo", sorted(IDIOMAS))
def test_preparo(codigo):
    exames_padrao = set(IDIOMAS["pt_BR"]["preparo"])
    preparo = IDIOMAS[codigo]["preparo"]
    # Um idioma pode ter menos exames (a ferramenta devolve NAO_ENCONTRADO), nunca exames novos.
    assert set(preparo) <= exames_padrao
    for exame, item in preparo.items():
        assert re.fullmatch(r"[A-Z0-9_]{2,40}", exame)
        assert item["nome"].strip() and item["texto"].strip()
        assert isinstance(item["versao"], int) and item["versao"] >= 1
        if codigo in FECHO:
            assert FECHO[codigo] in item["texto"], f"{codigo}/{exame}: falta a frase de fechamento"


@pytest.mark.parametrize("codigo", sorted(IDIOMAS))
def test_revisao_humana_concluida(codigo):
    # Bloqueia o deploy de texto que ninguem revisou (ADR-P11-03, seguranca clinica).
    d = IDIOMAS[codigo]
    assert "PENDENTE" not in d["revisao"]["revisado_por"], f"{codigo}: revisao pendente"
    assert d["revisao"]["data"], f"{codigo}: data da revisao vazia"
    for exame, item in d["preparo"].items():
        assert "PENDENTE" not in item["aprovado_por"], f"{codigo}/{exame}: preparo sem aprovacao"
