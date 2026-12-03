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
    mensagemOrientacao  texto aprovado do registro, no idioma do contato (vazio em NENHUMA)

Seguranca:
- O texto e verificado contra as listas de TODOS os idiomas: o paciente pode trocar
  de idioma num momento de susto. So a mensagem sai no idioma do contato.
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


def classificar(texto: str, idioma: str = "", registro: dict = None) -> tuple:
    registro = registro or _REGISTRO
    categoria = detectar_categoria(texto, registro)
    if categoria == "NENHUMA":
        return "NENHUMA", ""
    codigo = idioma_da_resposta(idioma, registro)
    return categoria, registro["idiomas"][codigo]["mensagens"][categoria]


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

        categoria, mensagem = classificar(texto, idioma)
        _log(evento="emergencia_verificada", contact_id=contact_id, categoria=categoria,
             idioma=idioma_da_resposta(idioma, _REGISTRO))
        return {"status": "OK", "categoria": categoria, "mensagemOrientacao": mensagem}
    except Exception as erro:  # falha segura: o flow trata ERRO como emergencia
        _log(evento="erro", contact_id=contact_id, tipo=type(erro).__name__)
        mensagem = MSG_FALHA
        if _REGISTRO is not None:
            codigo = idioma_da_resposta(idioma, _REGISTRO)
            mensagem = _REGISTRO["idiomas"][codigo]["mensagens"]["EMERGENCIA_MEDICA"]
        return {"status": "ERRO", "categoria": "EMERGENCIA_MEDICA", "mensagemOrientacao": mensagem}
