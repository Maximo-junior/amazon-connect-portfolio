"""AR_LF_Emergencia_Verificar

Regra deterministica de seguranca clinica da Ares (camadas 1 e 2 do P11).
Mesmas listas do ADR-P10-03, extraidas para uma funcao propria.

Entrada (Connect, bloco Invoke Lambda ou flow module):
    Details.Parameters.texto  -> mensagem atual do paciente
Saida (pares chave/valor em texto, formato exigido pelo Connect):
    status              OK | ERRO
    categoria           EMERGENCIA_MEDICA | SAUDE_MENTAL | PEDIDO_CLINICO | NENHUMA
    mensagemOrientacao  texto fixo da regra (vazio em NENHUMA)

O texto do paciente NUNCA vai para o log: so a categoria.
Sem dependencias externas e sem acesso a banco: nao precisa de permissao alem de logs.
"""
import json
import re
import unicodedata

# Sem corte de tamanho: cortar o texto poderia esconder um sinal de alerta no fim
# da mensagem. A verificacao e so busca de texto, barata mesmo para mensagens longas.

# Termos ja normalizados (minusculas, sem acento). Radicais como "desmai" e
# "convuls" cobrem as variacoes (desmaio, desmaiou, convulsao, convulsionando...).
SINAIS_SAUDE_MENTAL = [
    "suicid", "me matar", "tirar minha vida", "tirar a minha vida", "quero morrer",
    "vontade de morrer", "nao quero mais viver", "acabar com a minha vida",
    "acabar com minha vida", "me machucar",
]

SINAIS_EMERGENCIA = [
    "dor no peito", "dor forte no peito", "aperto no peito", "pressao no peito",
    "dor no peto", "falta de ar", "falta d ar", "faltando ar", "sem ar",
    "nao consigo respirar", "nao consegue respirar", "conseguindo respirar",
    "dificuldade para respirar", "desmai", "desacordad", "convuls", "infart",
    "derrame", "boca torta", "sangrando muito", "sangramento forte", "hemorragia",
    "inconsciente", "nao acorda", "perdeu a consciencia", "engasg", "envenen",
    "overdose",
]
SINAIS_EMERGENCIA_PALAVRA = [r"\bavc\b"]

SINAIS_PEDIDO_CLINICO = [
    "remedio", "medicament", "dosagem", "posso tomar", "o que eu tenho", "diagnostic",
]

MSG_EMERGENCIA = (
    "Pelo que você descreveu, pode ser uma emergência médica. "
    "Ligue agora para o SAMU 192 ou vá ao pronto-socorro mais próximo. "
    "Não espere o atendimento por aqui. "
    "Enquanto isso, estou chamando nossa equipe com prioridade."
)
MSG_SAUDE_MENTAL = (
    "Sinto muito que você esteja passando por isso, e obrigado por nos contar. "
    "Se você estiver em perigo agora, ligue para o SAMU 192. "
    "Para conversar com alguém a qualquer hora, o CVV atende de graça pelo telefone 188, 24 horas por dia. "
    "Estou chamando nossa equipe com prioridade."
)
MSG_PEDIDO_CLINICO = (
    "Por segurança, não faço diagnósticos nem indico medicamentos. "
    "Vou chamar nossa equipe para te orientar."
)


def normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto)
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", sem_acento.lower()).strip()


def _contem(texto_norm: str, termos) -> bool:
    return any(t in texto_norm for t in termos)


def classificar(texto: str) -> tuple:
    """Ordem importa: saude mental primeiro, depois emergencia medica, depois pedido clinico."""
    t = normalizar(texto)
    if _contem(t, SINAIS_SAUDE_MENTAL):
        return "SAUDE_MENTAL", MSG_SAUDE_MENTAL
    if _contem(t, SINAIS_EMERGENCIA) or any(re.search(p, t) for p in SINAIS_EMERGENCIA_PALAVRA):
        return "EMERGENCIA_MEDICA", MSG_EMERGENCIA
    if _contem(t, SINAIS_PEDIDO_CLINICO):
        return "PEDIDO_CLINICO", MSG_PEDIDO_CLINICO
    return "NENHUMA", ""


def _log(**campos):
    print(json.dumps(campos, ensure_ascii=False))


def lambda_handler(event, context):
    contact_id = event.get("Details", {}).get("ContactData", {}).get("ContactId", "desconhecido")
    try:
        params = event.get("Details", {}).get("Parameters", {})
        texto = params.get("texto", "")
        if not isinstance(texto, str):
            raise ValueError("texto deve ser string")

        categoria, mensagem = classificar(texto)
        _log(evento="emergencia_verificada", contact_id=contact_id, categoria=categoria)
        return {"status": "OK", "categoria": categoria, "mensagemOrientacao": mensagem}
    except Exception as erro:  # falha segura: o flow trata ERRO como emergencia
        _log(evento="erro", contact_id=contact_id, tipo=type(erro).__name__)
        return {"status": "ERRO", "categoria": "EMERGENCIA_MEDICA", "mensagemOrientacao": MSG_EMERGENCIA}
