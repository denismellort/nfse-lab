from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

from lxml import etree


ROOT = Path(__file__).resolve().parents[1]

SAMPLE_DIR = ROOT / "intel" / "samples" / "xml"
XSD_PATH = (
    ROOT
    / "intel"
    / "official"
    / "xsd"
    / "v1.01"
    / "Schemas"
    / "1.01"
    / "DPS_v1.01.xsd"
)

REPORT_DIR = ROOT / "docs" / "validation"
REPORT_MD = REPORT_DIR / "DPS_SAMPLE_VALIDATION.md"
REPORT_JSON = REPORT_DIR / "dps-sample-validation.json"

NFSE_NAMESPACE = "http://www.sped.fazenda.gov.br/nfse"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for block in iter(lambda: file.read(65536), b""):
            digest.update(block)

    return digest.hexdigest()


def find_sample_xml() -> Path:
    candidates = sorted(SAMPLE_DIR.glob("4205407*.xml"))

    if not candidates:
        candidates = sorted(SAMPLE_DIR.glob("*.xml"))

    if not candidates:
        raise FileNotFoundError(
            f"Nenhum XML encontrado em: {SAMPLE_DIR}"
        )

    return candidates[0]


def text_or_empty(element: etree._Element | None) -> str:
    if element is None or element.text is None:
        return ""

    return element.text.strip()


def main() -> int:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    sample_path = find_sample_xml()

    parser = etree.XMLParser(
        remove_blank_text=False,
        resolve_entities=False,
        no_network=True,
        huge_tree=False,
    )

    xml_tree = etree.parse(str(sample_path), parser)
    xml_root = xml_tree.getroot()

    dps_nodes = xml_root.xpath(
        ".//*[local-name()='DPS' and "
        "namespace-uri()='http://www.sped.fazenda.gov.br/nfse']"
    )

    if len(dps_nodes) != 1:
        raise ValueError(
            "Era esperada exatamente uma DPS dentro da NFS-e, "
            f"mas foram encontradas {len(dps_nodes)}."
        )

    dps_element = deepcopy(dps_nodes[0])

    xsd_tree = etree.parse(str(XSD_PATH), parser)
    schema = etree.XMLSchema(xsd_tree)

    is_valid = schema.validate(dps_element)

    errors = [
        {
            "line": entry.line,
            "column": entry.column,
            "domain": entry.domain_name,
            "type": entry.type_name,
            "level": entry.level_name,
            "message": entry.message,
        }
        for entry in schema.error_log
    ]

    namespace = {"nfse": NFSE_NAMESPACE}

    result = {
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "valid": is_valid,
        "sample_xml": str(sample_path.relative_to(ROOT)),
        "sample_sha256": sha256(sample_path),
        "xsd": str(XSD_PATH.relative_to(ROOT)),
        "xsd_sha256": sha256(XSD_PATH),
        "nfse_root": etree.QName(xml_root).localname,
        "dps_root": etree.QName(dps_element).localname,
        "dps_version": dps_element.get("versao"),
        "environment": text_or_empty(
            dps_element.find(".//nfse:tpAmb", namespace)
        ),
        "series": text_or_empty(
            dps_element.find(".//nfse:serie", namespace)
        ),
        "dps_number": text_or_empty(
            dps_element.find(".//nfse:nDPS", namespace)
        ),
        "competence_date": text_or_empty(
            dps_element.find(".//nfse:dCompet", namespace)
        ),
        "errors": errors,
    }

    REPORT_JSON.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    status = "VALIDADA" if is_valid else "NÃO VALIDADA"

    lines = [
        "# Validação da DPS de homologação",
        "",
        f"**Resultado:** {status}",
        "",
        "## Artefatos",
        "",
        f"- XML: `{result['sample_xml']}`",
        f"- SHA-256 do XML: `{result['sample_sha256']}`",
        f"- XSD: `{result['xsd']}`",
        f"- SHA-256 do XSD: `{result['xsd_sha256']}`",
        f"- Versão declarada da DPS: `{result['dps_version']}`",
        "",
        "## DPS examinada",
        "",
        f"- Ambiente: `{result['environment']}`",
        f"- Série: `{result['series']}`",
        f"- Número: `{result['dps_number']}`",
        f"- Competência: `{result['competence_date']}`",
        "",
        "## Interpretação",
        "",
    ]

    if is_valid:
        lines.extend([
            "A DPS incorporada à NFS-e emitida no ambiente de Produção "
            "Restrita foi aceita pelo schema oficial `DPS_v1.01.xsd`.",
            "",
            "Isso confirma a conformidade estrutural do XML com o XSD. "
            "Não confirma, isoladamente, que todas as escolhas fiscais "
            "estejam corretas para uma emissão real.",
        ])
    else:
        lines.extend([
            "A DPS incorporada à NFS-e não foi aceita diretamente pelo "
            "schema selecionado.",
            "",
            "Isso pode indicar divergência de versão, exigência adicional "
            "do schema, diferença entre a DPS transmitida e a DPS incorporada "
            "à NFS-e, ou erro estrutural que deve ser investigado.",
        ])

    lines.extend([
        "",
        "## Erros do validador",
        "",
    ])

    if errors:
        for index, error in enumerate(errors, start=1):
            lines.extend([
                f"### Erro {index}",
                "",
                f"- Linha: `{error['line']}`",
                f"- Coluna: `{error['column']}`",
                f"- Nível: `{error['level']}`",
                f"- Tipo: `{error['type']}`",
                f"- Mensagem: {error['message']}",
                "",
            ])
    else:
        lines.append("Nenhum erro de schema foi registrado.")
        lines.append("")

    lines.extend([
        "## Observações",
        "",
        "- O XML original não é alterado.",
        "- Apenas o elemento `DPS` incorporado à NFS-e é validado.",
        "- A validação utiliza o XSD oficial armazenado na workspace.",
        "- O resultado JSON permite processamento automatizado futuro.",
        "",
    ])

    REPORT_MD.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )

    print(f"Resultado: {status}")
    print(f"Relatório: {REPORT_MD.relative_to(ROOT)}")
    print(f"JSON: {REPORT_JSON.relative_to(ROOT)}")

    if errors:
        print("\nErros:")
        for error in errors:
            print(
                f"- linha {error['line']}: "
                f"{error['message']}"
            )

    return 0 if is_valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
