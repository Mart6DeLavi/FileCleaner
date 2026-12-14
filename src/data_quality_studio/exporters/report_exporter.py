"""Eksport raportów: dziennika audytu oraz profilu danych."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from ..core.audit_logger import AuditEntry, AuditLogger
from ..core.profiler import DatasetProfile
from ..utils.exceptions import DataValidationError, ExportError


class ReportExporter:
    """Tworzy raporty audytu (JSON/CSV) i tekstowe raporty profilu."""

    def export_audit(
        self, source: AuditLogger | Iterable[AuditEntry], path: str | Path
    ) -> Path:
        """Eksportuje dziennik audytu; format wynika z rozszerzenia pliku."""
        destination = Path(path).expanduser()
        if destination.suffix.lower() == ".csv":
            return self._export_audit_csv(source, destination)
        return self._export_audit_json(source, destination)

    def export_audit_json(
        self, source: AuditLogger | Iterable[AuditEntry], path: str | Path
    ) -> Path:
        """Eksportuje dziennik audytu do JSON."""
        return self._export_audit_json(source, Path(path))

    def export_audit_csv(
        self, source: AuditLogger | Iterable[AuditEntry], path: str | Path
    ) -> Path:
        """Eksportuje dziennik audytu do CSV."""
        return self._export_audit_csv(source, Path(path))

    def export_profile_report(
        self,
        profile: DatasetProfile,
        path: str | Path,
        dataset_name: str = "zbiór danych",
    ) -> Path:
        """Zapisuje czytelny raport tekstowy z profilem zbioru."""
        destination = self._prepare_path(path, ".txt")
        lines = [
            "RAPORT PROFILU DANYCH",
            "=" * 60,
            f"Zbiór: {dataset_name}",
            f"Wiersze: {profile.rows}",
            f"Kolumny: {profile.columns}",
            f"Brakujące wartości: {profile.total_missing} ({profile.missing_pct:.2f}%)",
            f"Duplikaty: {profile.duplicate_rows} ({profile.duplicate_pct:.2f}%)",
            f"Wartości odstające (IQR): {profile.outlier_count}",
            f"Ocena jakości: {profile.quality_score:.2f}/100 ({profile.quality_label})",
            "",
            "PROFIL KOLUMN",
            "-" * 60,
        ]
        for column in profile.column_profiles:
            lines.append(
                f"* {column.name} [{column.dtype}, {column.kind}] – "
                f"kompletne: {column.non_null}, braki: {column.missing} "
                f"({column.missing_pct:.2f}%), unikalne: {column.unique}"
            )
            if column.kind == "numeryczna":
                lines.append(
                    f"    średnia={column.mean}, mediana={column.median}, "
                    f"odch.std={column.std}, min={column.minimum}, max={column.maximum}, "
                    f"Q25={column.q25}, Q50={column.q50}, Q75={column.q75}"
                )
            if column.mode is not None:
                lines.append(
                    f"    dominanta={column.mode} (częstość: {column.mode_frequency})"
                )
        try:
            destination.write_text("\n".join(lines) + "\n", encoding="utf-8")
        except OSError as exc:
            raise ExportError(
                f"Nie udało się zapisać raportu „{destination}”."
            ) from exc
        return destination

    # ------------------------------------------------------------------
    # Wewnętrzne
    # ------------------------------------------------------------------
    @staticmethod
    def _entries_of(
        source: AuditLogger | Iterable[AuditEntry],
    ) -> list[AuditEntry]:
        if isinstance(source, AuditLogger):
            return list(source.entries)
        return list(source)

    def _export_audit_json(
        self, source: AuditLogger | Iterable[AuditEntry], path: Path
    ) -> Path:
        destination = self._prepare_path(path, ".json")
        entries = self._entries_of(source)
        payload = {
            "entry_count": len(entries),
            "entries": [entry.to_dict() for entry in entries],
        }
        try:
            destination.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        except OSError as exc:
            raise ExportError(
                f"Nie udało się zapisać raportu „{destination}”."
            ) from exc
        return destination

    def _export_audit_csv(
        self, source: AuditLogger | Iterable[AuditEntry], path: Path
    ) -> Path:
        destination = self._prepare_path(path, ".csv")
        entries = self._entries_of(source)
        try:
            # Delegacja do AuditLogger zapewnia spójny format.
            logger_instance = AuditLogger()
            for entry in entries:
                logger_instance._entries.append(entry)  # noqa: SLF001
            return logger_instance.export_csv(destination)
        except DataValidationError:
            raise
        except OSError as exc:
            raise ExportError(
                f"Nie udało się zapisać raportu „{destination}”."
            ) from exc

    @staticmethod
    def _prepare_path(path: str | Path, default_suffix: str) -> Path:
        destination = Path(path).expanduser()
        if destination.suffix.lower() not in {".json", ".csv", ".txt"}:
            destination = destination.with_suffix(default_suffix)
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise ExportError(
                f"Nie można utworzyć katalogu „{destination.parent}”."
            ) from exc
        return destination


__all__ = ["ReportExporter"]
