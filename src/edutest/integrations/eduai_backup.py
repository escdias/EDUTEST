"""Read-only validator for EDUAI local backup JSON files.

The validator deliberately reports structure and integrity evidence only. It
never changes the input file and never copies note text, task titles, amounts,
or other user content into its report.
"""
from __future__ import annotations

import json
import math
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Callable

VALIDATOR_VERSION = "0.6.0"
EXPECTED_FORMAT = "eduai-local-backup"
SUPPORTED_SCHEMA_VERSION = 2
MAX_BACKUP_BYTES = 10 * 1024 * 1024

_GROUPS = (
    ("finances", "Finanças"),
    ("tasks", "Tarefas"),
    ("notes", "Notas e memória"),
    ("areaRecords", "Registros das áreas"),
    ("habits", "Hábitos"),
    ("commitments", "Agenda / compromissos"),
    ("goals", "Metas"),
)
_SCHEMA_V1_GROUPS = {"finances", "tasks", "notes", "areaRecords"}


class DuplicateJSONKeyError(ValueError):
    """Raised when an object repeats the same JSON key."""


def _object_without_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateJSONKeyError(f"Chave JSON repetida: {key}")
        result[key] = value
    return result


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value: Any) -> bool:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(float(value))
    except (OverflowError, ValueError):
        return False


def _is_text(value: Any, *, allow_empty: bool = False) -> bool:
    return isinstance(value, str) and (allow_empty or bool(value.strip()))


def _is_iso_datetime(value: Any) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


def _positive_id(record: dict[str, Any], key: str = "id") -> bool:
    return _is_int(record.get(key)) and record[key] > 0


def _positive_timestamp(record: dict[str, Any], key: str) -> bool:
    return _is_int(record.get(key)) and record[key] > 0


def _check(checks: list[dict[str, Any]], check_id: str, name: str,
           status: str, details: str, evidence: list[str] | None = None) -> None:
    checks.append({
        "check_id": check_id,
        "name": name,
        "status": status,
        "details": details,
        "evidence": evidence or [],
    })


def _validate_collection(data: dict[str, Any], key: str, label: str,
                         checks: list[dict[str, Any]]) -> list[dict[str, Any]] | None:
    value = data.get(key)
    if not isinstance(value, list):
        _check(checks, f"DATA-{key.upper()}", f"Estrutura: {label}", "FAIL",
               f"data.{key} precisa existir e ser uma lista.", [f"data.{key}"])
        return None
    _check(checks, f"DATA-{key.upper()}", f"Estrutura: {label}", "PASS",
           f"Coleção válida com {len(value)} registro(s).", [f"data.{key}: {len(value)} registro(s)"])
    return value


def _validate_records(key: str, records: list[dict[str, Any]],
                       checks: list[dict[str, Any]]) -> None:
    errors: list[str] = []
    ids: set[int] = set()
    duplicates = 0
    for index, record in enumerate(records):
        where = f"data.{key}[{index}]"
        if not isinstance(record, dict):
            errors.append(f"{where} precisa ser um objeto.")
            continue
        if not _positive_id(record):
            errors.append(f"{where}.id precisa ser um inteiro positivo.")
        else:
            record_id = record["id"]
            if record_id in ids:
                duplicates += 1
                errors.append(f"{where}.id está duplicado na coleção.")
            ids.add(record_id)
        if not _positive_timestamp(record, "createdAt"):
            errors.append(f"{where}.createdAt precisa ser um timestamp inteiro positivo em milissegundos.")

        if key == "finances":
            if not _is_text(record.get("kind")):
                errors.append(f"{where}.kind precisa ser um texto não vazio.")
            if not _is_text(record.get("description")):
                errors.append(f"{where}.description precisa ser um texto não vazio.")
            if not _is_number(record.get("amount")) or record.get("amount", -1) < 0:
                errors.append(f"{where}.amount precisa ser um número finito maior ou igual a zero.")
        elif key == "tasks":
            if not _is_text(record.get("title")):
                errors.append(f"{where}.title precisa ser um texto não vazio.")
            if not _is_text(record.get("priority")):
                errors.append(f"{where}.priority precisa ser um texto não vazio.")
            if not isinstance(record.get("done"), bool):
                errors.append(f"{where}.done precisa ser booleano.")
        elif key == "notes":
            if not _is_text(record.get("text")):
                errors.append(f"{where}.text precisa ser um texto não vazio.")
            if "category" in record and not _is_text(record["category"], allow_empty=True):
                errors.append(f"{where}.category precisa ser texto quando informado.")
        elif key == "areaRecords":
            for field in ("area", "title", "details"):
                if not _is_text(record.get(field), allow_empty=(field == "details")):
                    errors.append(f"{where}.{field} precisa ser texto válido.")
        elif key == "habits":
            if not _is_text(record.get("title")):
                errors.append(f"{where}.title precisa ser um texto não vazio.")
            if not _is_text(record.get("frequency")):
                errors.append(f"{where}.frequency precisa ser um texto não vazio.")
            if not isinstance(record.get("archived"), bool):
                errors.append(f"{where}.archived precisa ser booleano.")
        elif key == "commitments":
            if not _is_text(record.get("title")):
                errors.append(f"{where}.title precisa ser um texto não vazio.")
            if not _is_text(record.get("details"), allow_empty=True):
                errors.append(f"{where}.details precisa ser texto.")
            if not _positive_timestamp(record, "startsAt"):
                errors.append(f"{where}.startsAt precisa ser um timestamp inteiro positivo em milissegundos.")
            if not _is_int(record.get("reminderMinutes")):
                errors.append(f"{where}.reminderMinutes precisa ser inteiro.")
            if not isinstance(record.get("completed"), bool):
                errors.append(f"{where}.completed precisa ser booleano.")
            if "repeatRule" in record and not _is_text(record["repeatRule"], allow_empty=True):
                errors.append(f"{where}.repeatRule precisa ser texto quando informado.")
            if "reminderDeliveredFor" in record and not _is_int(record["reminderDeliveredFor"]):
                errors.append(f"{where}.reminderDeliveredFor precisa ser inteiro quando informado.")
        elif key == "goals":
            if not _is_text(record.get("title")):
                errors.append(f"{where}.title precisa ser um texto não vazio.")
            if not _is_text(record.get("details"), allow_empty=True):
                errors.append(f"{where}.details precisa ser texto.")
            progress = record.get("progress")
            if not _is_number(progress) or not 0 <= progress <= 100:
                errors.append(f"{where}.progress precisa ser número entre 0 e 100.")
            if not _positive_timestamp(record, "dueAt"):
                errors.append(f"{where}.dueAt precisa ser um timestamp inteiro positivo em milissegundos.")

    if errors:
        _check(checks, f"RECORDS-{key.upper()}", f"Integridade: {dict(_GROUPS).get(key, key)}",
               "FAIL", f"Foram encontrados {len(errors)} problema(s) na coleção.", errors[:20])
    else:
        _check(checks, f"RECORDS-{key.upper()}", f"Integridade: {dict(_GROUPS).get(key, key)}",
               "PASS", f"{len(records)} registro(s) com campos e tipos válidos; nenhum ID duplicado.",
               [f"data.{key}: {len(records)} registro(s)"])


def _validate_checkins(data: dict[str, Any], checks: list[dict[str, Any]]) -> None:
    records = _validate_collection(data, "habitCheckins", "Check-ins de hábitos", checks)
    if records is None:
        return
    errors: list[str] = []
    habit_records = data.get("habits")
    habit_ids = {
        item.get("id") for item in habit_records
        if isinstance(habit_records, list) and isinstance(item, dict) and _positive_id(item)
    } if isinstance(habit_records, list) else set()
    seen_ids: set[int] = set()
    seen_periods: set[tuple[int, str]] = set()
    for index, record in enumerate(records):
        where = f"data.habitCheckins[{index}]"
        if not isinstance(record, dict):
            errors.append(f"{where} precisa ser um objeto.")
            continue
        if not _positive_id(record):
            errors.append(f"{where}.id precisa ser um inteiro positivo.")
        elif record["id"] in seen_ids:
            errors.append(f"{where}.id está duplicado na coleção.")
        else:
            seen_ids.add(record["id"])
        habit_id = record.get("habitId")
        if not _is_int(habit_id) or habit_id not in habit_ids:
            errors.append(f"{where}.habitId não referencia um hábito existente.")
        period = record.get("periodKey")
        if not isinstance(period, str) or not re.fullmatch(r"\d{8}", period):
            errors.append(f"{where}.periodKey precisa usar o formato YYYYMMDD.")
        else:
            try:
                datetime.strptime(period, "%Y%m%d")
            except ValueError:
                errors.append(f"{where}.periodKey não representa uma data válida.")
        if not _positive_timestamp(record, "completedAt"):
            errors.append(f"{where}.completedAt precisa ser um timestamp inteiro positivo em milissegundos.")
        if _is_int(habit_id) and isinstance(period, str):
            pair = (habit_id, period)
            if pair in seen_periods:
                errors.append(f"{where} repete o check-in do mesmo hábito no mesmo período.")
            seen_periods.add(pair)
    if errors:
        _check(checks, "RECORDS-HABITCHECKINS", "Integridade: Check-ins de hábitos", "FAIL",
               f"Foram encontrados {len(errors)} problema(s) nos check-ins.", errors[:20])
    else:
        _check(checks, "RECORDS-HABITCHECKINS", "Integridade: Check-ins de hábitos", "PASS",
               f"{len(records)} check-in(s) válido(s), com referências para hábitos existentes.",
               [f"data.habitCheckins: {len(records)} registro(s)"])


def _summary(checks: list[dict[str, Any]]) -> dict[str, int]:
    counts = {status: 0 for status in ("PASS", "FAIL", "BLOCKED")}
    for item in checks:
        counts[item["status"]] += 1
    counts["TOTAL"] = len(checks)
    return counts


def _overall_status(summary: dict[str, int]) -> str:
    if summary["FAIL"]:
        return "FAIL"
    if summary["BLOCKED"]:
        return "BLOCKED"
    return "PASS"


def validate_eduai_payload(payload: Any, *, source_name: str = "<memory>") -> dict[str, Any]:
    """Validate an already-decoded EDUAI backup payload (without mutating it)."""
    checks: list[dict[str, Any]] = []
    if not isinstance(payload, dict):
        _check(checks, "ROOT-001", "Estrutura principal", "FAIL",
               "A raiz do backup precisa ser um objeto JSON.", ["$"])
        summary = _summary(checks)
        return _build_report(source_name, None, None, None, checks, summary)

    if payload.get("format") != EXPECTED_FORMAT:
        _check(checks, "META-FORMAT", "Formato do backup", "FAIL",
               "O campo format não corresponde a eduai-local-backup.", ["format"])
    else:
        _check(checks, "META-FORMAT", "Formato do backup", "PASS",
               "Formato EDUAI reconhecido.", ["format"])

    schema = payload.get("schemaVersion")
    if not _is_int(schema) or schema < 1:
        _check(checks, "META-SCHEMA", "Versão do schema", "FAIL",
               "schemaVersion precisa ser um inteiro positivo.", ["schemaVersion"])
    elif schema > SUPPORTED_SCHEMA_VERSION:
        _check(checks, "META-SCHEMA", "Versão do schema", "BLOCKED",
               f"Schema {schema} é mais novo que o máximo suportado ({SUPPORTED_SCHEMA_VERSION}); não é seguro presumir compatibilidade.",
               ["schemaVersion"])
    else:
        _check(checks, "META-SCHEMA", "Versão do schema", "PASS",
               f"Schema {schema} reconhecido.", ["schemaVersion"])

    app_version = payload.get("appVersion")
    if not _is_text(app_version):
        _check(checks, "META-APP-VERSION", "Versão do aplicativo", "FAIL",
               "appVersion precisa ser um texto não vazio.", ["appVersion"])
    else:
        _check(checks, "META-APP-VERSION", "Versão do aplicativo", "PASS",
               "Metadado appVersion presente.", ["appVersion"])

    exported_at = payload.get("exportedAt")
    if not _is_iso_datetime(exported_at):
        _check(checks, "META-EXPORTED-AT", "Data de exportação", "FAIL",
               "exportedAt precisa ser uma data ISO 8601 com fuso horário.", ["exportedAt"])
    else:
        _check(checks, "META-EXPORTED-AT", "Data de exportação", "PASS",
               "Data de exportação ISO 8601 válida.", ["exportedAt"])

    data = payload.get("data")
    if not isinstance(data, dict):
        _check(checks, "DATA-ROOT", "Objeto de dados", "FAIL",
               "O campo data precisa ser um objeto JSON.", ["data"])
        summary = _summary(checks)
        return _build_report(source_name, schema if _is_int(schema) else None,
                             app_version if _is_text(app_version) else None,
                             exported_at if _is_text(exported_at) else None,
                             checks, summary)
    _check(checks, "DATA-ROOT", "Objeto de dados", "PASS", "Objeto data presente.", ["data"])

    if _is_int(schema) and schema > SUPPORTED_SCHEMA_VERSION:
        for key, label in _GROUPS:
            _check(checks, f"GROUP-{key.upper()}", label, "BLOCKED",
                   "Não verificado porque a versão do schema ainda não é suportada.", [f"data.{key}"])
        summary = _summary(checks)
        return _build_report(source_name, schema, app_version, exported_at, checks, summary, data=data)

    groups_to_check = _GROUPS if schema == 2 else tuple(x for x in _GROUPS if x[0] in _SCHEMA_V1_GROUPS)
    for key, label in groups_to_check:
        records = _validate_collection(data, key, label, checks)
        if records is not None:
            _validate_records(key, records, checks)

    if schema == 2:
        _validate_checkins(data, checks)
    else:
        for key, label in (("habits", "Hábitos"), ("commitments", "Agenda / compromissos"),
                           ("goals", "Metas"), ("habitCheckins", "Check-ins de hábitos")):
            _check(checks, f"GROUP-{key.upper()}", label, "BLOCKED",
                   "Schema 1 não contém cobertura suficiente para validar este grupo.", [f"data.{key}"])
        _check(checks, "SCHEMA-COVERAGE", "Cobertura dos sete grupos", "BLOCKED",
               "Backup schema 1 pode ser lido parcialmente, mas não comprova os sete grupos exigidos.",
               ["schemaVersion: 1"])

    summary = _summary(checks)
    return _build_report(source_name, schema if _is_int(schema) else None,
                         app_version if _is_text(app_version) else None,
                         exported_at if _is_text(exported_at) else None,
                         checks, summary, data=data)


def _inventory(data: dict[str, Any] | None, schema: int | None) -> dict[str, Any]:
    """Return counts only; never copy record values into the inventory."""
    keys = [key for key, _ in _GROUPS] + ["habitCheckins"]
    counts: dict[str, int | None] = {}
    for key in keys:
        if not isinstance(data, dict):
            counts[key] = None
        elif schema not in (1, 2):
            counts[key] = None
        elif schema == 1 and key not in _SCHEMA_V1_GROUPS:
            counts[key] = None
        elif key not in data or not isinstance(data.get(key), list):
            counts[key] = None
        else:
            counts[key] = len(data[key])
    core_counts = [counts[key] for key, _ in _GROUPS]
    known = [value for value in core_counts if value is not None]
    empty = [key for key, _ in _GROUPS if counts[key] == 0]
    populated = [key for key, _ in _GROUPS if isinstance(counts[key], int) and counts[key] > 0]
    return {
        "collections": counts,
        "core_group_count": len(_GROUPS),
        "groups_with_counts": len(known),
        "populated_groups": populated,
        "empty_groups": empty,
        "core_record_total": sum(known),
        "habit_checkin_total": counts["habitCheckins"],
    }


def _diagnostics(checks: list[dict[str, Any]], summary: dict[str, int],
                 inventory: dict[str, Any], schema: int | None,
                 exported_at: str | None, file_size_bytes: int | None,
                 max_bytes: int) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    status = _overall_status(summary)
    if status == "FAIL":
        failed = [item["check_id"] for item in checks if item["status"] == "FAIL"]
        items.append({
            "code": "BACKUP-VALIDATION-FAILED", "severity": "ERROR",
            "title": "Inconsistências encontradas",
            "message": f"{len(failed)} verificação(ões) reprovaram. O arquivo original não foi alterado.",
            "recommendation": "Revise os caminhos de campos indicados. Preserve o backup original e gere uma nova exportação no EDUAI antes de qualquer tentativa de recuperação.",
            "related_checks": failed[:30],
        })
    if status == "BLOCKED":
        code = "SCHEMA-UNSUPPORTED" if isinstance(schema, int) and schema > SUPPORTED_SCHEMA_VERSION else "SCHEMA-PARTIAL-COVERAGE"
        items.append({
            "code": code, "severity": "WARNING",
            "title": "Validação incompleta por compatibilidade",
            "message": "O arquivo não pôde ser homologado integralmente com a cobertura de schema disponível.",
            "recommendation": "Não edite o JSON manualmente. Atualize o EDUTEST para suportar esse schema ou exporte novamente em uma versão compatível do EDUAI.",
            "related_checks": [item["check_id"] for item in checks if item["status"] == "BLOCKED"][:30],
        })
    for key in inventory.get("empty_groups", []):
        items.append({
            "code": "EMPTY-GROUP", "severity": "INFO",
            "title": "Coleção sem registros",
            "message": f"A coleção data.{key} está vazia. Isso não é erro por si só.",
            "recommendation": "Nenhuma ação é necessária se a coleção estava vazia intencionalmente.",
            "related_checks": [f"DATA-{key.upper()}"],
        })
    if inventory.get("groups_with_counts") == len(_GROUPS) and inventory.get("core_record_total") == 0:
        items.append({
            "code": "BACKUP-EMPTY", "severity": "WARNING",
            "title": "Backup sem registros principais",
            "message": "As sete coleções principais estão presentes, mas não contêm registros.",
            "recommendation": "Confirme no EDUAI se os dados deveriam estar vazios antes de usar esse arquivo para restauração.",
            "related_checks": [f"DATA-{key.upper()}" for key, _ in _GROUPS],
        })
    if file_size_bytes is not None and max_bytes > 0 and file_size_bytes >= int(max_bytes * 0.8):
        items.append({
            "code": "FILE-NEAR-SIZE-LIMIT", "severity": "WARNING",
            "title": "Arquivo próximo ao limite de leitura",
            "message": f"O arquivo usa {file_size_bytes} bytes de um limite de {max_bytes} bytes.",
            "recommendation": "Mantenha o arquivo no armazenamento local. Se exceder o limite, avalie uma exportação segmentada ou aumente o limite conscientemente.",
            "related_checks": ["INPUT-SIZE"],
        })
    if _is_iso_datetime(exported_at):
        parsed = datetime.fromisoformat(exported_at.replace("Z", "+00:00"))
        now = datetime.now(timezone.utc)
        if parsed.astimezone(timezone.utc) > now.replace(microsecond=0) + timedelta(hours=24):
            items.append({
                "code": "EXPORT-DATE-FUTURE", "severity": "WARNING",
                "title": "Data de exportação no futuro",
                "message": "exportedAt está mais de 24 horas à frente do relógio atual.",
                "recommendation": "Confira a data e o fuso horário do aparelho usado para exportar o backup.",
                "related_checks": ["META-EXPORTED-AT"],
            })
    if not items:
        items.append({
            "code": "NO-ADDITIONAL-FINDINGS", "severity": "INFO",
            "title": "Nenhum alerta adicional",
            "message": "Além das verificações estruturais, não foram identificados alertas de diagnóstico.",
            "recommendation": "Mantenha o backup original em local privado e seguro.",
            "related_checks": [],
        })
    return items


def _build_report(source_name: str, schema: int | None, app_version: str | None,
                  exported_at: str | None, checks: list[dict[str, Any]],
                  summary: dict[str, int], *, data: dict[str, Any] | None = None,
                  file_size_bytes: int | None = None, max_bytes: int = MAX_BACKUP_BYTES,
                  include_source_name: bool = True) -> dict[str, Any]:
    inventory = _inventory(data, schema)
    diagnostics = _diagnostics(checks, summary, inventory, schema, exported_at,
                               file_size_bytes, max_bytes)
    diagnostic_summary = {
        severity: sum(1 for item in diagnostics if item["severity"] == severity)
        for severity in ("INFO", "WARNING", "ERROR")
    }
    return {
        "tool": "EDUTEST",
        "validator": "EDUTEST EDUAI Backup Diagnostic",
        "validator_version": VALIDATOR_VERSION,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_file": Path(source_name).name if include_source_name else None,
        "input_file_size_bytes": file_size_bytes,
        "backup": {
            "format": EXPECTED_FORMAT,
            "schema_version": schema,
            "app_version": app_version,
            "exported_at": exported_at,
        },
        "status": _overall_status(summary),
        "summary": summary,
        "data_inventory": inventory,
        "diagnostic_summary": diagnostic_summary,
        "diagnostics": diagnostics,
        "checks": checks,
        "privacy": {
            "read_only": True,
            "personal_record_content_included": False,
            "network_access_used": False,
            "note": "O relatório contém metadados, contagens e caminhos de campos; não reproduz títulos, notas, descrições nem valores financeiros.",
        },
    }


def validate_eduai_backup(path: str | Path, *, max_bytes: int = MAX_BACKUP_BYTES,
                          include_source_name: bool = True) -> dict[str, Any]:
    """Load and validate a backup JSON file without changing it."""
    file_path = Path(path)
    if not file_path.is_file():
        checks: list[dict[str, Any]] = []
        _check(checks, "INPUT-001", "Arquivo de entrada", "FAIL",
               "O arquivo indicado não existe ou não é um arquivo regular.", ["input"])
        summary = _summary(checks)
        return _build_report(file_path.name, None, None, None, checks, summary,
                             include_source_name=include_source_name)
    try:
        size = file_path.stat().st_size
        if size > max_bytes:
            checks = []
            _check(checks, "INPUT-SIZE", "Tamanho do arquivo", "FAIL",
                   f"Arquivo excede o limite de {max_bytes} bytes.", ["input.size"])
            return _build_report(file_path.name, None, None, None, checks, _summary(checks),
                                 file_size_bytes=size, max_bytes=max_bytes,
                                 include_source_name=include_source_name)
        raw = file_path.read_text(encoding="utf-8")
        payload = json.loads(raw, object_pairs_hook=_object_without_duplicate_keys,
                             parse_constant=lambda value: (_ for _ in ()).throw(ValueError(f"Número JSON inválido: {value}")))
    except (UnicodeDecodeError, json.JSONDecodeError, DuplicateJSONKeyError, OSError, ValueError, RecursionError) as exc:
        checks = []
        _check(checks, "INPUT-JSON", "Leitura do JSON", "FAIL",
               f"Não foi possível ler um JSON UTF-8 válido ({type(exc).__name__}). O conteúdo de entrada foi omitido do relatório.", ["input"])
        return _build_report(file_path.name, None, None, None, checks, _summary(checks),
                             include_source_name=include_source_name)
    report = validate_eduai_payload(payload, source_name=file_path.name)
    report["source_file"] = file_path.name if include_source_name else None
    report["input_file_size_bytes"] = size
    report["diagnostics"] = _diagnostics(report["checks"], report["summary"],
                                         report["data_inventory"],
                                         report["backup"]["schema_version"],
                                         report["backup"]["exported_at"], size, max_bytes)
    report["diagnostic_summary"] = {
        severity: sum(1 for item in report["diagnostics"] if item["severity"] == severity)
        for severity in ("INFO", "WARNING", "ERROR")
    }
    return report


def compare_eduai_backups(previous_path: str | Path, current_path: str | Path, *,
                          include_source_names: bool = False) -> dict[str, Any]:
    """Compare two backups using collection counts only; never compare record content."""
    previous = validate_eduai_backup(previous_path, include_source_name=include_source_names)
    current = validate_eduai_backup(current_path, include_source_name=include_source_names)
    previous_schema = previous["backup"].get("schema_version")
    current_schema = current["backup"].get("schema_version")
    if previous["status"] == "FAIL" or current["status"] == "FAIL":
        status = "FAIL"
    elif previous["status"] == "BLOCKED" or current["status"] == "BLOCKED" or previous_schema != current_schema:
        status = "BLOCKED"
    else:
        status = "PASS"
    groups: dict[str, Any] = {}
    comparable = status == "PASS"
    for key, label in _GROUPS:
        old_count = previous["data_inventory"]["collections"].get(key)
        new_count = current["data_inventory"]["collections"].get(key)
        delta = new_count - old_count if comparable and isinstance(old_count, int) and isinstance(new_count, int) else None
        groups[key] = {"label": label, "previous_count": old_count,
                       "current_count": new_count, "delta": delta}
    old_total = previous["data_inventory"].get("core_record_total")
    new_total = current["data_inventory"].get("core_record_total")
    total_delta = new_total - old_total if comparable and isinstance(old_total, int) and isinstance(new_total, int) else None
    return {
        "tool": "EDUTEST",
        "comparison_version": VALIDATOR_VERSION,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "previous": {"source_file": previous["source_file"],
                     "schema_version": previous_schema,
                     "app_version": previous["backup"].get("app_version"),
                     "validation_status": previous["status"]},
        "current": {"source_file": current["source_file"],
                    "schema_version": current_schema,
                    "app_version": current["backup"].get("app_version"),
                    "validation_status": current["status"]},
        "inventory_delta": {"groups": groups, "previous_total": old_total,
                            "current_total": new_total, "total_delta": total_delta},
        "privacy": {"record_values_compared": False,
                    "personal_record_content_included": False,
                    "note": "A comparação usa somente metadados e contagens por coleção; não compara nem reproduz conteúdo pessoal."},
        "next_step": "Revise os deltas de contagem. Um aumento ou redução não prova perda ou criação indevida; avalie junto ao histórico de uso do aplicativo."
    }
