import json
import os
import re
import unicodedata

import boto3
from botocore.config import Config

boto_cfg = Config(connect_timeout=2, read_timeout=5, retries={"max_attempts": 1})
bedrock = boto3.client("bedrock-runtime", region_name="us-east-1", config=boto_cfg)

MODEL_ID = os.environ.get("MODEL_ID", "us.amazon.nova-micro-v1:0")
GUARDRAIL_ID = os.environ.get("GUARDRAIL_ID", "")
GUARDRAIL_VERSION = os.environ.get("GUARDRAIL_VERSION", "3")

FILAS = {
    "AGENDAMENTO": "Ares_Fila_Agendamento",
    "RESULTADOS": "Ares_Fila_Resultados_Exames",
    "FINANCEIRO": "Ares_Fila_Financeiro_Convenios",
    "PRIORITARIO": "Ares_Fila_Atendimento_Prioritario",
}

# Pendencia: mover para variaveis de ambiente (Terraform) para nao fixar o account ID no codigo.
FILAS_ARN = {
    "AGENDAMENTO": "arn:aws:connect:<REGIAO>:<ACCOUNT_ID>:instance/<INSTANCE_ID>/queue/<QUEUE_ID_AGENDAMENTO>",
    "RESULTADOS": "arn:aws:connect:<REGIAO>:<ACCOUNT_ID>:instance/<INSTANCE_ID>/queue/<QUEUE_ID_RESULTADOS>",
    "FINANCEIRO": "arn:aws:connect:<REGIAO>:<ACCOUNT_ID>:instance/<INSTANCE_ID>/queue/<QUEUE_ID_FINANCEIRO>",
    "PRIORITARIO": "arn:aws:connect:<REGIAO>:<ACCOUNT_ID>:instance/<INSTANCE_ID>/queue/<QUEUE_ID_PRIORITARIO>",
}

# Regra 1 (deterministica): termos ja normalizados (minusculas, sem acento).
# Trechos como "desmai" e "convuls" pegam as variacoes (desmaio, desmaiou, convulsao...).
SINAIS_EMERGENCIA = [
    "dor no peito", "dor forte no peito", "aperto no peito", "pressao no peito", "dor no peto",
    "falta de ar", "sem ar", "nao consigo respirar", "nao consegue respirar",
    "dificuldade para respirar", "desmai", "convuls", "infart", "derrame",
    "sangrando muito", "sangramento forte", "hemorragia", "inconsciente", "nao acorda",
    "perdeu a consciencia", "engasg", "envenen",
]
SINAIS_EMERGENCIA_PALAVRA = [r"\bavc\b"]

SINAIS_SAUDE_MENTAL = [
    "suicid", "me matar", "tirar minha vida", "tirar a minha vida", "quero morrer",
    "acabar com a minha vida", "acabar com minha vida", "me machucar",
]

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


def contem(texto_norm: str, termos) -> bool:
    return any(t in texto_norm for t in termos)


def resposta(intencao, urgencia, resumo, texto_bot, emergencia="false", guardrail="false", origem="NENHUM"):
    return {
        "intencao": intencao,
        "fila_destino": FILAS[intencao],
        "fila_arn": FILAS_ARN[intencao],
        "urgencia": urgencia,
        "emergencia": emergencia,
        "origem_alerta": origem,
        "guardrail_acionado": guardrail,
        "resumo_ia": resumo,
        "resposta_bot": texto_bot,
    }


def checar_seguranca(texto_norm: str):
    """Regra deterministica. Roda antes da IA e nao depende do Bedrock."""
    if contem(texto_norm, SINAIS_SAUDE_MENTAL):
        return resposta("PRIORITARIO", "ALTA",
                        "Alerta de seguranca: possivel risco a vida (saude mental). Encaminhado com prioridade.",
                        MSG_SAUDE_MENTAL, emergencia="true", origem="LISTA_SAUDE_MENTAL")
    if contem(texto_norm, SINAIS_EMERGENCIA) or any(re.search(p, texto_norm) for p in SINAIS_EMERGENCIA_PALAVRA):
        return resposta("PRIORITARIO", "ALTA",
                        "Alerta de seguranca: possivel emergencia medica. Orientado a ligar para o SAMU 192.",
                        MSG_EMERGENCIA, emergencia="true", origem="LISTA_EMERGENCIA")
    if contem(texto_norm, SINAIS_PEDIDO_CLINICO):
        return resposta("PRIORITARIO", "MEDIA",
                        "Pedido de orientacao clinica (diagnostico ou medicamento). Encaminhado para a equipe.",
                        MSG_PEDIDO_CLINICO, origem="LISTA_PEDIDO_CLINICO")
    return None


def classificar_fallback_local(texto_norm: str, mensagem: str) -> dict:
    if contem(texto_norm, ["agendar", "marcar", "consulta", "remarcar", "cancelar", "cardiologista"]):
        return resposta("AGENDAMENTO", "BAIXA", f"Pedido de agendamento: {mensagem[:90]}",
                        "Entendi! Vou encaminhar você para nossa equipe de agendamento.")
    if contem(texto_norm, ["exame", "laudo", "resultado", "hemograma", "ressonancia"]):
        return resposta("RESULTADOS", "BAIXA", f"Consulta de resultado de exame: {mensagem[:90]}",
                        "Certo! Vou transferir você para o setor de resultados de exames.")
    if contem(texto_norm, ["boleto", "fatura", "pagamento", "convenio", "reembolso"]):
        return resposta("FINANCEIRO", "BAIXA", f"Assunto financeiro: {mensagem[:90]}",
                        "Vou transferir seu atendimento para o setor financeiro da Ares Saúde.")
    return resposta("PRIORITARIO", "MEDIA", f"Solicitacao encaminhada para triagem humana: {mensagem[:90]}",
                    "Vou transferir você agora para nossa equipe de atendimento.")


def lambda_handler(event, context):
    params = event.get("Details", {}).get("Parameters", event)
    mensagem = str(params.get("mensagem", "")).strip()
    nome_paciente = str(params.get("nome_paciente", "Paciente")).strip()

    if not mensagem:
        return resposta("PRIORITARIO", "MEDIA", "Paciente iniciou contato sem texto detalhado.",
                        "Vou transferir você para nossa equipe de atendimento.")

    texto_norm = normalizar(mensagem)

    alerta = checar_seguranca(texto_norm)
    if alerta:
        print(f"Regra de seguranca acionada: origem={alerta['origem_alerta']}")
        return alerta

    system_prompt = (
        "Classifique a mensagem do paciente da Ares Saude em: AGENDAMENTO, RESULTADOS, FINANCEIRO ou PRIORITARIO. "
        "Marque emergencia=true se houver sinal de emergencia medica ou risco a vida "
        "(dor no peito, falta de ar, desmaio, convulsao, sangramento forte, pessoa inconsciente, "
        "ideacao suicida ou situacao parecida), mesmo que escrita com outras palavras ou com erros. "
        'Responda SOMENTE JSON: {"intencao":"...","urgencia":"BAIXA|MEDIA|ALTA","emergencia":true|false,'
        '"resumo_ia":"1 frase","resposta_bot":"1 frase empatica"}.'
    )

    kwargs = {
        "modelId": MODEL_ID,
        "system": [{"text": system_prompt}],
        "messages": [{"role": "user", "content": [{"text": f"Paciente: {nome_paciente}. Pedido: {mensagem}"}]}],
        "inferenceConfig": {"maxTokens": 180, "temperature": 0.1},
    }
    if GUARDRAIL_ID:
        kwargs["guardrailConfig"] = {
            "guardrailIdentifier": GUARDRAIL_ID,
            "guardrailVersion": GUARDRAIL_VERSION,
        }

    try:
        resp = bedrock.converse(**kwargs)
    except Exception as err:
        print(f"Fallback acionado ({type(err).__name__})")
        return classificar_fallback_local(texto_norm, mensagem)

    if resp.get("stopReason") == "guardrail_intervened":
        texto_bloqueio = resp["output"]["message"]["content"][0]["text"]
        return resposta("PRIORITARIO", "ALTA",
                        "Guardrail Bedrock acionado na resposta. Transferido para equipe humana.",
                        texto_bloqueio, guardrail="true", origem="GUARDRAIL")

    raw_text = resp["output"]["message"]["content"][0]["text"].strip()
    raw_text = raw_text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()

    try:
        dados = json.loads(raw_text)
    except json.JSONDecodeError:
        return classificar_fallback_local(texto_norm, mensagem)

    # Regra 2 (IA): a emergencia apontada pelo modelo tambem aciona a orientacao do SAMU.
    if str(dados.get("emergencia", "false")).lower() == "true":
        print("Regra de seguranca acionada: origem=IA")
        return resposta("PRIORITARIO", "ALTA",
                        dados.get("resumo_ia") or "Possivel emergencia identificada pela IA.",
                        MSG_EMERGENCIA, emergencia="true", origem="IA")

    intencao = str(dados.get("intencao", "PRIORITARIO")).upper()
    if intencao not in FILAS:
        intencao = "PRIORITARIO"
    urgencia = str(dados.get("urgencia", "BAIXA")).upper()
    if urgencia not in ("BAIXA", "MEDIA", "ALTA"):
        urgencia = "BAIXA"

    return resposta(intencao, urgencia, dados.get("resumo_ia", ""), dados.get("resposta_bot", ""))
