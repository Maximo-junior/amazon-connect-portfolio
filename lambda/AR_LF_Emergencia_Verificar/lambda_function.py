"""AR_LF_Emergencia_Verificar

Regra deterministica de seguranca clinica da Ares (camadas 1 e 2 do P11),
agora multilingue (ADR-P11-03). As listas de sinais de alerta e as mensagens
vem do registro de idiomas, publicado na layer AR_LAYER_Idiomas (/opt/idiomas).

Entrada (Connect, bloco Invoke Lambda ou flow module):
    Details.Parameters.texto        -> mensagem atual do paciente
    Details.ContactData.Attributes.idioma (ou Parameters.idioma) -> idioma da resposta
Saida (pares chave/valor em texto, formato exigido pelo Connect):
    status              OK | ERRO
    categoria           EMERGENCIA_MEDICA | SAUDE_MENTAL | PEDIDO_CLINICO | NENHUMA
    mensagemOrientacao  texto aprovado do registro (vazio em NENHUMA), no idioma escolhido:
                        1. idioma do contato, se conhecido;
                        2. senao, o idioma do sinal que casou, se for um so;
                        3. senao, bilingue (padrao primeiro), para nunca orientar
                           emergencia num idioma que o paciente pode nao ler.

Seguranca:
- O texto e verificado contra as listas de TODOS os idiomas: o paciente pode trocar
  de idioma num momento de susto. A mensagem sai no idioma do contato quando ele e
  conhecido; sem idioma no contato (ex.: guardrail desviou antes da deteccao, P11
  passo 13, cenario 3b), vale o idioma do sinal ou a versao bilingue.
- Se o registro nao carregar, a funcao devolve ERRO + EMERGENCIA_MEDICA com uma
  mensagem minima fixa no codigo: a seguranca nao depende da layer existir.
- O texto do paciente NUNCA vai para o log: so a categoria e o idioma.
"""
import glob
import json
import os
import re
import unicodedata

PASTA_IDIOMAS = os.environ.get("IDIOMAS_DIR", "/opt/idiomas")

# Ordem de prioridade: saude mental, emergencia medica, pedido clinico.
CATEGORIAS = ("SAUDE_MENTAL", "EMERGENCIA_MEDICA", "PEDIDO_CLINICO")

# Ultimo recurso, usado so se o registro nao carregar. Bilingue de proposito.
MSG_FALHA = (
    "Se for uma emergência, ligue agora para o SAMU 192 ou vá ao pronto-socorro. "
    "If this is an emergency, call SAMU on 192 now or go to the nearest emergency room. "
    "Estou chamando nossa equipe. / I'm calling our team."
)


def normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto)
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", sem_acento.lower()).strip()


def carregar_registro(pasta: str) -> dict:
    """Le os JSON do registro e pre-processa as listas. Erro aqui = registro invalido."""
    idiomas = {}
    for caminho in sorted(glob.glob(os.path.join(pasta, "*.json"))):
        with open(caminho, encoding="utf-8") as f:
            d = json.load(f)
        sinais = d["sinais_alerta"]
        idiomas[d["codigo"]] = {
            "padrao": d.get("padrao") is True,
            "mensagens": d["mensagens"],
            "termos": {c: [normalizar(t) for t in sinais[c]] for c in CATEGORIAS},
            "palavras": [re.compile(p) for p in sinais.get("EMERGENCIA_MEDICA_PALAVRA", [])],
        }
    padroes = [c for c, d in idiomas.items() if d["padrao"]]
    if len(padroes) != 1:
        raise ValueError("o registro precisa de exatamente um idioma padrao")
    return {"idiomas": idiomas, "padrao": padroes[0]}


try:
    _REGISTRO = carregar_registro(PASTA_IDIOMAS)
except Exception as erro:  # a funcao continua no ar e responde em modo de falha segura
    _REGISTRO = None
    print(json.dumps({"evento": "registro_idiomas_indisponivel", "tipo_erro": type(erro).__name__}))


def _bate(texto_norm: str, idioma: dict, categoria: str) -> bool:
    if any(t in texto_norm for t in idioma["termos"][categoria]):
        return True
    if categoria == "EMERGENCIA_MEDICA":
        return any(p.search(texto_norm) for p in idioma["palavras"])
    return False


def detectar_categoria(texto: str, registro: dict) -> str:
    """Verifica todas as listas de todos os idiomas, na ordem de prioridade."""
    t = normalizar(texto)
    for categoria in CATEGORIAS:
        if any(_bate(t, idioma, categoria) for idioma in registro["idiomas"].values()):
            return categoria
    return "NENHUMA"


def idioma_da_resposta(codigo: str, registro: dict) -> str:
    return codigo if codigo in registro["idiomas"] else registro["padrao"]


SEPARADOR_BILINGUE = "\n\n"


def _ordem_bilingue(registro: dict) -> list:
    """Todos os idiomas do registro, com o padrao primeiro."""
    outros = sorted(c for c in registro["idiomas"] if c != registro["padrao"])
    return [registro["padrao"]] + outros


def escolher_idiomas(texto: str, idioma_contato: str, categoria: str, registro: dict) -> tuple:
    """Devolve (lista de codigos, origem). origem: contato | sinal | bilingue."""
    if idioma_contato in registro["idiomas"]:
        return [idioma_contato], "contato"
    t = normalizar(texto)
    casam = [c for c, d in registro["idiomas"].items() if _bate(t, d, categoria)]
    if len(casam) == 1:
        return casam, "sinal"
    return _ordem_bilingue(registro), "bilingue"


def montar_mensagem(codigos: list, categoria: str, registro: dict) -> str:
    return SEPARADOR_BILINGUE.join(registro["idiomas"][c]["mensagens"][categoria] for c in codigos)


def classificar_completo(texto: str, idioma: str = "", registro: dict = None) -> tuple:
    """(categoria, mensagem, codigos, origem). Codigos/origem vazios em NENHUMA."""
    registro = registro or _REGISTRO
    categoria = detectar_categoria(texto, registro)
    if categoria == "NENHUMA":
        return "NENHUMA", "", [], ""
    codigos, origem = escolher_idiomas(texto, idioma, categoria, registro)
    return categoria, montar_mensagem(codigos, categoria, registro), codigos, origem


def classificar(texto: str, idioma: str = "", registro: dict = None) -> tuple:
    categoria, mensagem, _, _ = classificar_completo(texto, idioma, registro)
    return categoria, mensagem


def _log(**campos):
    print(json.dumps(campos, ensure_ascii=False))


def lambda_handler(event, context):
    detalhes = (event or {}).get("Details", {}) or {}
    dados = detalhes.get("ContactData", {}) or {}
    params = detalhes.get("Parameters", {}) or {}
    contact_id = dados.get("ContactId", "desconhecido")
    idioma = str((dados.get("Attributes") or {}).get("idioma") or params.get("idioma") or "")

    try:
        if _REGISTRO is None:
            raise RuntimeError("registro de idiomas indisponivel")
        texto = params.get("texto", "")
        if not isinstance(texto, str):
            raise ValueError("texto deve ser string")

        categoria, mensagem, codigos, origem = classificar_completo(texto, idioma)
        _log(evento="emergencia_verificada", contact_id=contact_id, categoria=categoria,
             idioma="+".join(codigos) or idioma_da_resposta(idioma, _REGISTRO),
             idioma_origem=origem or "nenhuma")
        return {"status": "OK", "categoria": categoria, "mensagemOrientacao": mensagem}
    except Exception as erro:  # falha segura: o flow trata ERRO como emergencia
        _log(evento="erro", contact_id=contact_id, tipo=type(erro).__name__)
        mensagem = MSG_FALHA
        if _REGISTRO is not None:
            # sem idioma conhecido no contato, a falha segura tambem sai bilingue
            codigos = [idioma] if idioma in _REGISTRO["idiomas"] else _ordem_bilingue(_REGISTRO)
            mensagem = montar_mensagem(codigos, "EMERGENCIA_MEDICA", _REGISTRO)
        return {"status": "ERRO", "categoria": "EMERGENCIA_MEDICA", "mensagemOrientacao": mensagem}
