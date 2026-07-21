from copy import deepcopy
from pathlib import Path

from lxml import etree


ROOT = Path(__file__).resolve().parents[1]

XML_DIR = ROOT / "intel" / "samples" / "xml"
XSD_PATH = (
    ROOT
    / "intel"
    / "derived"
    / "xsd"
    / "v1.01-lxml-compat"
    / "DPS_v1.01.xsd"
)

REPORT_PATH = (
    ROOT
    / "docs"
    / "validation"
    / "DPS_COMPAT_VALIDATION.md"
)


def main() -> int:
    xml_candidates = sorted(XML_DIR.glob("4205407*.xml"))

    if not xml_candidates:
        raise FileNotFoundError(
            f"Nenhum XML encontrado em {XML_DIR}"
        )

    xml_path = xml_candidates[0]

    parser = etree.XMLParser(
        resolve_entities=False,
        no_network=True,
    )

    document = etree.parse(str(xml_path), parser)

    nodes = document.xpath(
        ".//*[local-name()='DPS' and "
        "namespace-uri()='http://www.sped.fazenda.gov.br/nfse']"
    )

    if len(nodes) != 1:
        raise ValueError(
            f"Esperada uma DPS; encontradas: {len(nodes)}"
        )

    dps = deepcopy(nodes[0])

    schema_document = etree.parse(str(XSD_PATH), parser)
    schema = etree.XMLSchema(schema_document)

    valid = schema.validate(dps)
    errors = list(schema.error_log)

    lines = [
        "# Validação diagnóstica da DPS",
        "",
        f"**Resultado:** {'VALIDADA' if valid else 'NÃO VALIDADA'}",
        "",
        "## Escopo",
        "",
        "- O XSD oficial original não foi alterado.",
        "- Foi utilizada uma cópia derivada para compatibilidade com o lxml.",
        "- Apenas as âncoras `^` e `$` do pattern da série foram removidas.",
        "",
        "## Resultado",
        "",
    ]

    if valid:
        lines.extend([
            "A DPS foi validada após a correção diagnóstica do pattern.",
            "",
            "Isso indica que a série `70000` era o único impedimento "
            "estrutural detectado pelo validador.",
        ])
    else:
        lines.append(
            "Ainda existem erros estruturais além do pattern da série."
        )

    lines.extend(["", "## Erros", ""])

    if errors:
        for error in errors:
            lines.append(
                f"- Linha {error.line}: {error.message}"
            )
    else:
        lines.append("Nenhum erro registrado.")

    REPORT_PATH.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )

    print(f"Resultado: {'VALIDADA' if valid else 'NÃO VALIDADA'}")
    print(f"Relatório: {REPORT_PATH.relative_to(ROOT)}")

    for error in errors:
        print(f"- linha {error.line}: {error.message}")

    return 0 if valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
