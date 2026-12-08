"""AR_LF_Idioma_Detectar: descobre o idioma do paciente pela mensagem (ADR-P11-03).

Entrada (Connect, bloco Invoke Lambda ou flow module):
    Details.Parameters.texto  -> mensagem atual do paciente
Saida (pares chave/valor em texto, formato exigido pelo Connect):
    status          DETECTADO | INDEFINIDO | ERRO
    idioma          codigo do registro (ex.: en_US). Em INDEFINIDO e ERRO, o padrao.
    confianca       score do Comprehend com 2 casas ("" quando nao houve chamada)
    motivo          "" | texto_curto | confianca_baixa | idioma_nao_suportado | erro

Regras:
- Os idiomas aceitos e os codigos do detector ("en" -> en_US) vem do registro
  config/idiomas, publicado na layer AR_LAYER_Idiomas (/opt/idiomas). Novo idioma
  = novo JSON; este codigo nao muda.
- Texto com menos de 20 caracteres nao vai ao Comprehend: a API exige no minimo
  20 e "oi"/"hi" nao dizem nada. O flow tenta de novo na proxima mensagem.
- So os primeiros 300 caracteres sao enviados: e o minimo cobrado por chamada
  (3 unidades de 100) e basta para detectar idioma. Menos custo e menos dado pessoal
  saindo da funcao.
- Abaixo do limiar de confianca, o idioma nao e trocado (INDEFINIDO).
- O texto do paciente NUNCA vai para o log.
"""
import glob
import json
import os

PASTA_IDIOMAS = os.environ.get("IDIOMAS_DIR", "/opt/idiomas")
IDIOMA_PADRAO_FALLBACK = os.environ.get("IDIOMA_PADRAO", "pt_BR")
LIMIAR = float(os.environ.get("LIMIAR_CONFIANCA", "0.80"))
MIN_CARACTERES = 20
MAX_CARACTERES = 300

try:
    import boto3
    from botocore.config import Config

    _comprehend = boto3.client(
        "comprehend",
        config=Config(connect_timeout=0.5, read_timeout=1,
                      retries={"mode": "standard", "total_max_attempts": 1}),
    )
except ImportError:  # testes locais sem boto3
    _comprehend = None


def carregar_registro(pasta):
    """Monta o mapa codigo do detector -> codigo do registro e acha o padrao."""
    mapa, padroes = {}, []
    for caminho in sorted(glob.glob(os.path.join(pasta, "*.json"))):
        with open(caminho, encoding="utf-8") as f:
            d = json.load(f)
        if d.get("padrao") is True:
            padroes.append(d["codigo"])
        for cod in d["codigos_detector"]:
            if cod in mapa:
                raise ValueError(f"codigo de detector repetido: {cod}")
            mapa[cod] = d["codigo"]
    if len(padroes) != 1:
        raise ValueError("o registro precisa de exatamente um idioma padrao")
    return {"mapa": mapa, "padrao": padroes[0]}


try:
    _REGISTRO = carregar_registro(PASTA_IDIOMAS)
except Exception as erro:
    _REGISTRO = None
    print(json.dumps({"evento": "registro_idiomas_indisponivel", "tipo_erro": type(erro).__name__}))


def _resposta(status, idioma, confianca="", motivo=""):
    return {"status": status, "idioma": idioma, "confianca": confianca, "motivo": motivo}


def _log(contact_id, resposta, codigo="", tamanho=0):
    print(json.dumps({"evento": "idioma_detectado", "contact_id": contact_id,
                      "status": resposta["status"], "idioma": resposta["idioma"],
                      "codigo_detector": codigo, "confianca": resposta["confianca"],
                      "motivo": resposta["motivo"], "tamanho_texto": tamanho}))


def detectar(texto, registro, cliente):
    """Devolve (resposta, codigo_detector). Separado do handler para testar."""
    padrao = registro["padrao"]
    limpo = " ".join(str(texto or "").split())
    if len(limpo) < MIN_CARACTERES:
        return _resposta("INDEFINIDO", padrao, motivo="texto_curto"), ""

    resultado = cliente.detect_dominant_language(Text=limpo[:MAX_CARACTERES])
    linguas = resultado.get("Languages") or []
    if not linguas:
        return _resposta("INDEFINIDO", padrao, motivo="confianca_baixa"), ""

    melhor = linguas[0]
    codigo = str(melhor.get("LanguageCode", ""))
    score = float(melhor.get("Score", 0))
    confianca = f"{score:.2f}"
    # "pt-BR" ou "zh-TW" tambem casam com "pt" / "zh"
    idioma = registro["mapa"].get(codigo) or registro["mapa"].get(codigo.split("-")[0])

    if idioma is None:
        return _resposta("INDEFINIDO", padrao, confianca, "idioma_nao_suportado"), codigo
    if score < LIMIAR:
        return _resposta("INDEFINIDO", padrao, confianca, "confianca_baixa"), codigo
    return _resposta("DETECTADO", idioma, confianca), codigo


def lambda_handler(event, context):
    detalhes = (event or {}).get("Details", {}) or {}
    contact_id = (detalhes.get("ContactData") or {}).get("ContactId", "")
    texto = (detalhes.get("Parameters") or {}).get("texto", "")
    tamanho = len(str(texto or ""))

    if _REGISTRO is None:
        resposta = _resposta("ERRO", IDIOMA_PADRAO_FALLBACK, motivo="erro")
        _log(contact_id, resposta, tamanho=tamanho)
        return resposta

    try:
        resposta, codigo = detectar(texto, _REGISTRO, _comprehend)
    except Exception as erro:  # falha segura: segue no idioma padrao
        print(json.dumps({"evento": "idioma_detectar_erro", "contact_id": contact_id,
                          "tipo_erro": type(erro).__name__}))
        resposta, codigo = _resposta("ERRO", _REGISTRO["padrao"], motivo="erro"), ""

    _log(contact_id, resposta, codigo, tamanho)
    return resposta
