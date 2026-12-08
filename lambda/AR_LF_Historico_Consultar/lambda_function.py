"""AR_LF_Historico_Consultar: o paciente falou com a Ares nas ultimas 48 horas?

Le o item mais recente do paciente em AR_TB_HistoricoContatos e confere em
codigo se ele ainda vale (expira_em no futuro). O TTL do DynamoDB pode levar
dias para apagar um item vencido, entao ele nao decide a regra de negocio.

O pacienteId vem do atributo do contato (gravado pelo flow depois da
identificacao). O parametro so e usado se o atributo nao existir.
Devolve so categorias fechadas, nunca texto livre.
"""
import json
import os
import re
import time
from datetime import datetime, timezone

TABELA = os.environ.get("TABELA_HISTORICO", "AR_TB_HistoricoContatos")

_PACIENTE_VALIDO = re.compile(r"^\d{4,10}$")
_MOTIVOS = {"AGENDAMENTO", "RESULTADOS", "FINANCEIRO", "PREPARO", "PRIORITARIO", "OUTRO"}
_CANAIS = {"CHAT", "WHATSAPP"}

# Cliente criado na fase Init (fora do handler).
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


def _resposta(status, motivo="", canal="", horas=""):
    return {"status": status, "motivoAnterior": motivo,
            "canalAnterior": canal, "horasDesde": horas}


def _horas_desde(registrado_em, agora):
    instante = datetime.strptime(registrado_em, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    return max(0, int((agora - instante.timestamp()) // 3600))


def _paciente_do_evento(dados, parametros):
    atributo = str((dados.get("Attributes") or {}).get("pacienteId", "")).strip()
    if atributo:
        return atributo, "atributo"
    return str(parametros.get("pacienteId", "")).strip(), "parametro"


def lambda_handler(event, context):
    detalhes = (event or {}).get("Details", {}) or {}
    dados = detalhes.get("ContactData", {}) or {}
    parametros = detalhes.get("Parameters", {}) or {}
    contact_id = dados.get("ContactId", "")

    paciente_id, origem = _paciente_do_evento(dados, parametros)
    if not _PACIENTE_VALIDO.match(paciente_id):
        print(json.dumps({"evento": "historico_consultado", "contact_id": contact_id,
                          "origem": origem, "status": "SEM_RECONTATO", "motivo_log": "paciente_invalido"}))
        return _resposta("SEM_RECONTATO")

    try:
        resultado = _dynamodb.query(
            TableName=TABELA,
            KeyConditionExpression="paciente_id = :p",
            ExpressionAttributeValues={":p": {"S": paciente_id}},
            ProjectionExpression="registrado_em, canal, motivo, expira_em",
            ScanIndexForward=False,
            Limit=1,
        )
        itens = resultado.get("Items", [])
        agora = _agora()
        if not itens or float(itens[0].get("expira_em", {}).get("N", "0")) <= agora:
            resposta = _resposta("SEM_RECONTATO")
        else:
            item = itens[0]
            motivo = item.get("motivo", {}).get("S", "")
            canal = item.get("canal", {}).get("S", "")
            resposta = _resposta(
                "COM_RECONTATO",
                motivo if motivo in _MOTIVOS else "OUTRO",
                canal if canal in _CANAIS else "",
                str(_horas_desde(item["registrado_em"]["S"], agora)),
            )
    except Exception as erro:  # falha segura: o agente segue sem recontato
        print(json.dumps({"evento": "historico_consultar_erro", "contact_id": contact_id,
                          "tipo_erro": type(erro).__name__}))
        return _resposta("ERRO")

    print(json.dumps({"evento": "historico_consultado", "contact_id": contact_id,
                      "origem": origem, "status": resposta["status"]}))
    return resposta
