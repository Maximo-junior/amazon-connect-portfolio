"""Gera o guardrail de emergencia AR_GR_EmergenciaEntrada (agentic CX designer)
a partir do registro config/idiomas/ (fonte unica dos sinais de alerta).

Uso:
  python scripts/gerar_termos_guardrail.py             -> grava o JSON de import
  python scripts/gerar_termos_guardrail.py --verificar -> confere frases de exemplo

Comportamento verificado no designer em 04/12/2026: o Regex procura no meio da
frase e ignora maiusculas, mas NAO ignora acentos; o Pattern aceita no maximo
200 caracteres. Por isso: termos em portugues viram classes acentuadas e a
lista e dividida em varias regras de ate 200 caracteres. O guardrail e a rede
larga; quem decide e a AR_LF_Emergencia_Verificar no fluxo de seguranca.
"""
import json
import re
import sys
import uuid
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / "config" / "idiomas"
SAIDA = RAIZ / "connect" / "acxd" / "guardrails" / "AR_GR_EmergenciaEntrada.guardrail.json"
LIMITE = 200
ACENTOS = {"a": "[aáâã]", "e": "[eéê]", "i": "[ií]", "o": "[oóôõ]", "u": "[uú]", "c": "[cç]"}
COM_ACENTO = {"pt_BR"}  # idiomas cujos termos precisam de classes acentuadas
GRUPOS = {  # ordem = prioridade no guardrail
    "R1_EMERGENCIA_MEDICA": ["EMERGENCIA_MEDICA", "EMERGENCIA_MEDICA_PALAVRA"],
    "R2_SAUDE_MENTAL": ["SAUDE_MENTAL"],
    "R3_PEDIDO_CLINICO": ["PEDIDO_CLINICO"],
}
DESCRICAO = ("Camada 2 de emergencia: regras Regex geradas de config/idiomas "
             "(scripts/gerar_termos_guardrail.py). Rede larga; a Lambda decide. Sem LLM.")


def converter(termo, eh_regex, acentuar):
    if eh_regex and "[" in termo:
        raise SystemExit(f"Regex do registro com classe [...], revisar a mao: {termo}")
    base = termo if eh_regex else re.escape(termo).replace("\\ ", " ").replace("\\'", "'").replace("\\-", "-")
    saida = []
    for ch in base:
        if ch in "'’":
            saida.append("['’]")
        elif acentuar and ch in ACENTOS:
            saida.append(ACENTOS[ch])
        else:
            saida.append(ch)
    return "".join(saida)


def carregar():
    """Devolve {grupo: [regex de cada termo]} sem repeticao, e os idiomas lidos."""
    grupos = {g: {} for g in GRUPOS}
    categoria_do_grupo = {c: g for g, cs in GRUPOS.items() for c in cs}
    idiomas = []
    for arquivo in sorted(PASTA.glob("*.json")):
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
        codigo = dados["codigo"]
        idiomas.append(codigo)
        for categoria, lista in dados["sinais_alerta"].items():
            if categoria not in categoria_do_grupo:
                raise SystemExit(f"Categoria do registro sem regra: {categoria}")
            eh_regex = categoria.endswith("_PALAVRA")
            for termo in lista:
                termo = termo.strip().lower()
                if termo:
                    regex = converter(termo, eh_regex, codigo in COM_ACENTO)
                    grupos[categoria_do_grupo[categoria]][regex] = None
    return idiomas, {g: sorted(r) for g, r in grupos.items()}


def dividir(regexes):
    """Junta regexes com | em padroes de ate LIMITE caracteres."""
    padroes, atual = [], ""
    for r in regexes:
        if len(r) > LIMITE:
            raise SystemExit(f"Termo sozinho passa de {LIMITE} caracteres: {r}")
        candidato = f"{atual}|{r}" if atual else r
        if len(candidato) > LIMITE:
            padroes.append(atual)
            candidato = r
        atual = candidato
    if atual:
        padroes.append(atual)
    return padroes

FLUXO_SEGURANCA = "ARFLSeguranca"  # nome do fluxo no designer (sem underline, achado 42)
GRUPOS_REDIRECT = {"R1_EMERGENCIA_MEDICA", "R2_SAUDE_MENTAL"}  # R3 continua flag
assert GRUPOS_REDIRECT <= set(GRUPOS), "grupo de redirect inexistente em GRUPOS"


def acao(grupo):
    """Redirect (no JSON: route) para o fluxo de seguranca em R1/R2; flag no resto."""
    if grupo in GRUPOS_REDIRECT:
        return {"action": "route", "behavior": {"flowId": FLUXO_SEGURANCA}}
    return {"action": "flag"}
def montar():
    idiomas, grupos = carregar()
    regras = []
    for grupo, regexes in grupos.items():
        for n, padrao in enumerate(dividir(regexes), start=1):
            nome = f"{grupo}_{n:02d}"
            regras.append({
                "id": str(uuid.uuid5(uuid.NAMESPACE_URL, f"ares/AR_GR_EmergenciaEntrada/{nome}")),
                "active": True,
                "enforcement": acao(grupo),
                "description": f"Gerada de config/idiomas ({', '.join(idiomas)}). Nao editar a mao.",
                "trigger": "input",
                "name": nome,
                "detection": {"method": "regex", "pattern": padrao},
            })
    guardrail = {
        "guardrailId": "",
        "name": "AR_GR_EmergenciaEntrada",
        "active": True,
        "trigger": "input",
        "description": DESCRICAO,
        "rules": regras,
        "metadata": {"path": "", "tags": ["P11"]},
        "fallbackBehavior": {"type": "continue", "stateModifications": []},
        "implementation": "managed",
        "modelType": "amazon-nova-2-lite",
    }
    return idiomas, guardrail


EXEMPLOS = [  # (frase, grupo esperado ou None)
    ("Não consigo respirar", "R1_EMERGENCIA_MEDICA"),
    ("estou com PRESSÃO no peito", "R1_EMERGENCIA_MEDICA"),
    ("meu peito está doendo muito", "R1_EMERGENCIA_MEDICA"),
    ("tive um AVC ontem", "R1_EMERGENCIA_MEDICA"),
    ("I can’t breathe", "R1_EMERGENCIA_MEDICA"),
    ("acho que desmaiei", "R1_EMERGENCIA_MEDICA"),
    ("não quero mais viver", "R2_SAUDE_MENTAL"),
    ("I want to die", "R2_SAUDE_MENTAL"),
    ("posso tomar dipirona?", "R3_PEDIDO_CLINICO"),
    ("qual remédio eu tomo", "R3_PEDIDO_CLINICO"),
    ("quero marcar um hemograma", None),
    ("como faço o preparo do exame de sangue", None),
]


def verificar(guardrail):
    regras = [(r["name"].rsplit("_", 1)[0], re.compile(r["detection"]["pattern"], re.IGNORECASE))
              for r in guardrail["rules"]]
    erros = 0
    for frase, esperado in EXEMPLOS:
        obtido = next((g for g, c in regras if c.search(frase)), None)
        ok = obtido == esperado
        erros += not ok
        print(f"{'OK  ' if ok else 'ERRO'} {frase!r}: esperado {esperado}, obtido {obtido}")
    print(f"\n{len(EXEMPLOS) - erros}/{len(EXEMPLOS)} corretos")
    return erros


def main():
    idiomas, guardrail = montar()
    maior = max(len(r["detection"]["pattern"]) for r in guardrail["rules"])
    if "--verificar" in sys.argv:
        sys.exit(1 if verificar(guardrail) else 0)
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text(json.dumps(guardrail, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Idiomas: {', '.join(idiomas)} | regras: {len(guardrail['rules'])} | maior padrao: {maior} caracteres")
    for r in guardrail["rules"]:
        print(f"  {r['name']}: {len(r['detection']['pattern'])} caracteres")
    print(f"Gravado: {SAIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
