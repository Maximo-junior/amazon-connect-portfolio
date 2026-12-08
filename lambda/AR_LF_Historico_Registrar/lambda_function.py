"""AR_LF_Historico_Registrar: grava o fim do contato em AR_TB_HistoricoContatos.

Chamada pelo flow (nao e ferramenta do agente). Grava so categorias fechadas:
canal, motivo e desfecho. Nunca grava texto do paciente.

pacienteId vem do atributo do contato. Sem paciente identificado, nao grava.
O canal vem do proprio contato (Channel e o subtipo do WhatsApp); o parametro
"canal" so e usado se o evento nao trouxer essa informacao.
"""
import json
import os
import re
import time
from datetime import datetime, timezone

TABELA = os.environ.get("TABELA_HISTORICO", "AR_TB_HistoricoContatos")
VALIDADE_SEGUNDOS = 48 * 3600

_PACIENTE_VALIDO = re.compile(r"^\d{4,10}$")
# Mesma lista da AR_LF_Historico_Consultar (classificador do P10 + PREPARO do P11).
MOTIVOS = {"AGENDAMENTO", "RESULTADOS", "FINANCEIRO", "PREPARO", "PRIORITARIO", "OUTRO"}
DESFECHOS = {"RESOLVIDO_IA", "ESCALADO", "FALLBACK", "EMERGENCIA"}
CANAIS = {"CHAT", "WHATSAPP"}

try:
    import boto3
    from botocore.config import Config

    _dynamodb = boto3.client(
        "dynamodb",
        config=Config(connect_timeout=0.5, read_timeout=1,
                      retries={"mode": "standard", "total_max_attempts": 1}),
    )
except ImportError:  # testes locais sem boto3
    _dynamodb = None


def _agora():
    return time.time()


def descobrir_canal(dados, parametros):
    subtipo = (((dados.get("SegmentAttributes") or {}).get("connect:Subtype") or {})
               .get("ValueString", ""))
    if subtipo == "connect:WhatsApp":
        return "WHATSAPP"
    if dados.get("Channel") == "CHAT":
        return "CHAT"
    canal = str(parametros.get("canal", "")).strip().upper()
    return canal if canal in CANAIS else ""


def _log(contact_id, status, **extra):
    print(json.dumps({"evento": "historico_registro", "contact_id": contact_id,
                      "status": status, **extra}))


def lambda_handler(event, context):
    detalhes = (event or {}).get("Details", {}) or {}
    dados = detalhes.get("ContactData", {}) or {}
    parametros = detalhes.get("Parameters", {}) or {}
    contact_id = str(dados.get("ContactId", ""))

    paciente_id = str((dados.get("Attributes") or {}).get("pacienteId", "")).strip()
    if not _PACIENTE_VALIDO.match(paciente_id):
        _log(contact_id, "IGNORADO", motivo_log="sem_paciente")
        return {"status": "IGNORADO"}

    canal = descobrir_canal(dados, parametros)
    desfecho = str(parametros.get("desfecho", "")).strip().upper()
    motivo = str(parametros.get("motivo", "")).strip().upper()
    if motivo not in MOTIVOS:
        motivo = "OUTRO"
    if not canal or desfecho not in DESFECHOS or not contact_id:
        _log(contact_id, "INVALIDO", canal_ok=bool(canal), desfecho_ok=desfecho in DESFECHOS)
        return {"status": "INVALIDO"}

    agora = _agora()
    registrado_em = datetime.fromtimestamp(agora, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        _dynamodb.put_item(
            TableName=TABELA,
            Item={
                "paciente_id": {"S": paciente_id},
                "registrado_em": {"S": registrado_em},
                "contact_id": {"S": contact_id},
                "canal": {"S": canal},
                "motivo": {"S": motivo},
                "desfecho": {"S": desfecho},
                "expira_em": {"N": str(int(agora) + VALIDADE_SEGUNDOS)},
            },
            # Nunca sobrescreve um registro existente com a mesma chave.
            ConditionExpression="attribute_not_exists(registrado_em)",
        )
    except Exception as erro:
        nome = type(erro).__name__
        if nome == "ConditionalCheckFailedException":
            _log(contact_id, "JA_REGISTRADO")
            return {"status": "JA_REGISTRADO"}
        _log(contact_id, "ERRO", tipo_erro=nome)
        return {"status": "ERRO"}

    _log(contact_id, "REGISTRADO", canal=canal, motivo=motivo, desfecho=desfecho)
    return {"status": "REGISTRADO"}
