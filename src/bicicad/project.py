"""Salvar e abrir projeto do bicicad (.bicicad.json).

O arquivo guarda a geometria, as medidas de bike fit e os padrões de
montagem, com versão de formato e validação na leitura. Campos desconhecidos
são rejeitados para evitar arquivos silenciosamente corrompidos.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any

from .bikefit import FitInput, validate_fit_input
from .geometry import FrameParams, validate_params
from .standards import FrameStandards, validate_standards

PROJECT_VERSION = 1


@dataclass(frozen=True)
class Project:
    """Estado serializável do aplicativo."""

    params: FrameParams = field(default_factory=FrameParams)
    fit: FitInput = field(default_factory=FitInput)
    standards: FrameStandards = field(default_factory=FrameStandards)


def _parse_known(cls: type, data: Any, section: str) -> Any:
    if not isinstance(data, dict):
        raise ValueError(f"{section}: esperado objeto JSON")
    known = {f.name for f in fields(cls)}
    unknown = sorted(set(data) - known)
    if unknown:
        raise ValueError(f"{section}: campos desconhecidos: {', '.join(unknown)}")
    return cls(**data)


def project_to_dict(project: Project) -> dict[str, Any]:
    return {
        "version": PROJECT_VERSION,
        "params": asdict(project.params),
        "fit": asdict(project.fit),
        "standards": asdict(project.standards),
    }


def project_from_dict(data: Any) -> Project:
    if not isinstance(data, dict):
        raise ValueError("projeto: esperado objeto JSON")
    if data.get("version") != PROJECT_VERSION:
        raise ValueError(
            f"projeto: versão {data.get('version')!r} não suportada "
            f"(esperada {PROJECT_VERSION})"
        )
    params = _parse_known(FrameParams, data.get("params", {}), "params")
    fit = _parse_known(FitInput, data.get("fit", {}), "fit")
    standards = _parse_known(FrameStandards, data.get("standards", {}), "standards")
    validate_params(params)
    validate_fit_input(fit)
    validate_standards(standards)
    return Project(params=params, fit=fit, standards=standards)


def save_project(project: Project, path: str) -> None:
    """Grava o projeto em JSON indentado e UTF-8."""
    validate_params(project.params)
    validate_fit_input(project.fit)
    validate_standards(project.standards)
    Path(path).write_text(
        json.dumps(project_to_dict(project), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def load_project(path: str) -> Project:
    """Lê e valida um projeto; lança ValueError com a causa do problema."""
    try:
        raw = Path(path).read_text(encoding="utf-8")
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"projeto: JSON inválido ({exc})") from exc
    return project_from_dict(data)
