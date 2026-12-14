# Dokumentacja API

Pakiet: `data_quality_studio`. Kod źródłowy znajduje się w `src/`. Wszystkie
publiczne funkcje i metody mają type hints oraz docstringi po polsku.

## 1. Punkt wejścia

### `app.py`

```python
def configure_logging(level: int = logging.INFO) -> None
def create_app(session: DataSession | None = None) -> MainWindow
def run() -> None
def open_dataset(path: str | Path) -> MainWindow
```

- `create_app` tworzy okno bez uruchamiania pętli zdarzeń (używane w testach).
- `run` konfiguruje logowanie, tworzy aplikację i wywołuje `mainloop`.
- `open_dataset` wczytuje plik przez `CsvLoader` i zwraca gotowe okno.

## 2. Konfiguracja

### `config.py`

Stałe niemutowalne:

| Grupa | Przykłady |
| --- | --- |
| Informacje | `APP_NAME`, `APP_NAME_SHORT`, `VERSION` |
| Ścieżki | `PROJECT_ROOT`, `OUTPUTS_DIR`, `TEST_DATA_DIR`, `DOCS_DIR` |
| Kolory | `COLORS["background"]`, `COLORS["accent"]`, `COLORS["error"]` |
| Czcionki | `FONT_FAMILY`, `FONT_SIZE_SMALL` … `FONT_SIZE_DISPLAY` |
| Okno | `WINDOW_WIDTH`, `WINDOW_HEIGHT`, `WINDOW_MIN_WIDTH`, `WINDOW_MIN_HEIGHT` |
| Tabela | `TABLE_PAGE_SIZE`, `TABLE_PAGE_SIZES`, `TABLE_MAX_CELL_LENGTH` |
| Import | `ENCODINGS`, `DEFAULT_ENCODING`, `SEPARATOR_LABELS` |
| Wykresy | `DEFAULT_BINS`, `MIN_BINS`, `MAX_BINS`, `DEFAULT_TOP_N`, `MAX_TOP_N`, `CHART_DEFAULT_SIZE`, `CHART_DPI` |
| IQR | `IQR_FACTOR`, `MIN_IQR_OBSERVATIONS` |

## 3. Wyjątki i walidatory

### `utils/exceptions.py`

```text
DataQualityError
├── DataLoadError
│   ├── MissingFileError
│   └── EmptyDatasetError
├── DataValidationError
├── CleaningError
├── OutlierDetectionError
├── VisualizationError
└── ExportError
```

`DataQualityError` przechowuje czytelny komunikat w atrybucie `message` i
pozwala pobrać go przez `str(error)`.

### `utils/validators.py`

```python
require_dataframe(dataframe, name="zbiór danych") -> pd.DataFrame
require_column(dataframe, column) -> str
is_numeric_column(dataframe, column) -> bool
is_categorical_column(dataframe, column) -> bool
require_numeric_column(dataframe, column) -> str
require_categorical_column(dataframe, column) -> str
require_not_empty(dataframe) -> pd.DataFrame
validate_range(minimum, maximum) -> tuple[float, float]
validate_positive_int(value, name="wartość", minimum=1) -> int
```

Walidatory rzucają `DataValidationError` z komunikatami po polsku. Kolumny
logiczne nie są uznawane za numeryczne.

## 4. Modele danych

### `core/models.py`

```python
@dataclass(frozen=True)
class DatasetMetadata:
    file_name: str = "zbiór danych"
    source_path: str | None = None
    separator: str | None = None
    encoding: str | None = None
    loaded_at: datetime | None = None
    rows: int = 0
    columns: int = 0
    def to_dict(self) -> dict[str, Any]

@dataclass(frozen=True)
class LoadedDataset:
    dataframe: pd.DataFrame
    path: Path
    separator: str
    encoding: str
    @property
    def metadata(self) -> DatasetMetadata

@dataclass
class CleaningResult:
    dataframe: pd.DataFrame
    rows_before: int
    rows_after: int
    affected_rows: int = 0
    affected_values: int = 0
    affected_columns: list[str] = field(default_factory=list)
    description: str = ""
    operation: str = ""
    parameters: dict[str, Any] = field(default_factory=dict)
    @property
    def rows_removed(self) -> int
    @property
    def columns_removed(self) -> int
    def summary(self) -> str
```

## 5. Import danych

### `core/data_loader.py`

```python
class CsvLoader:
    def load(
        self,
        path: str | Path,
        separator: str | None = None,
        encoding: str | None = None,
    ) -> LoadedDataset

    def detect_encoding(self, path: str | Path) -> str
    def detect_separator(self, text_sample: str) -> str

def load_csv(path, separator=None, encoding=None) -> LoadedDataset
```

Błędy: `MissingFileError`, `EmptyDatasetError`, `DataLoadError`.

## 6. Profilowanie

### `core/profiler.py`

```python
@dataclass
class ColumnProfile:
    name: str
    dtype: str
    kind: str
    non_null: int
    missing: int
    missing_pct: float
    unique: int
    mean: float | None = None
    median: float | None = None
    std: float | None = None
    minimum: float | None = None
    maximum: float | None = None
    q25: float | None = None
    q50: float | None = None
    q75: float | None = None
    mode: str | None = None
    mode_frequency: int | None = None
    mode_pct: float | None = None
    def as_dict(self) -> dict[str, Any]

@dataclass
class DatasetProfile:
    rows: int
    columns: int
    total_cells: int
    total_missing: int
    missing_pct: float
    duplicate_rows: int
    duplicate_pct: float
    numeric_columns: list[str]
    categorical_columns: list[str]
    column_profiles: list[ColumnProfile]
    outlier_count: int
    outlier_details: dict[str, int]
    quality_score: float
    quality_label: str
    def as_dict(self) -> dict[str, Any]
    def profile_frame(self) -> pd.DataFrame

class DatasetProfiler:
    def __init__(self, outlier_detector: IQRDetector | None = None)
    def profile(self, dataframe: pd.DataFrame) -> DatasetProfile
    def profile_column(self, series: pd.Series) -> ColumnProfile
    @staticmethod
    def quality_label(score: float) -> str
    def detect_issues(self, dataframe: pd.DataFrame) -> list[str]
```

Pusty `DataFrame` daje profil zerowy z oceną 100, co zapobiega awarii GUI po
usunięciu wszystkich wierszy.

## 7. Czyszczenie

### `core/cleaner.py`

```python
FILL_STRATEGIES = ("mean", "median", "mode", "constant")
INVALID_POLICIES = ("to_nan", "keep")
OUTLIER_ACTIONS = ("mark", "remove", "clip")

class DataCleaner:
    def remove_missing_rows(df, columns=None) -> CleaningResult
    def remove_missing_columns(df, threshold=0.0) -> CleaningResult
    def fill_missing(df, column, strategy, constant=None) -> CleaningResult
    def fill_missing_constant(df, column, value) -> CleaningResult
    def remove_duplicates(df, subset=None) -> CleaningResult
    def convert_to_numeric(df, column, invalid_policy="to_nan") -> CleaningResult
    def handle_outliers(df, column, action, factor=1.5) -> CleaningResult
```

Wszystkie metody zwracają nową ramkę i nie modyfikują wejścia. Nazwy operacji
trafiające do audytu: `remove_missing_rows`, `remove_missing_columns`,
`fill_missing_values`, `remove_duplicates`, `convert_invalid_values`,
`mark_outliers`, `remove_outliers`, `clip_outliers`.

## 8. Reguły jakości

### `core/quality_rules.py`

```python
@dataclass(frozen=True)
class RangeRule:
    column: str
    minimum: float
    maximum: float
    def to_dict(self) -> dict[str, Any]

@dataclass
class RangeValidationResult:
    column: str
    minimum: float
    maximum: float
    total_rows: int
    valid_count: int
    invalid_count: int
    missing_count: int
    below_count: int
    above_count: int
    invalid_indices: list[Any]
    invalid_values: list[float]
    @property
    def all_valid(self) -> bool
    def summary(self) -> str
    def as_dict(self) -> dict[str, Any]

class RangeValidator:
    def validate(df, column, minimum, maximum) -> RangeValidationResult
    def invalid_rows(df, result) -> pd.DataFrame
    def valid_rows(df, result) -> pd.DataFrame

class DuplicateDetector:
    @staticmethod
    def count(df, subset=None) -> int
    @staticmethod
    def find_duplicates(df, subset=None) -> pd.DataFrame
    @staticmethod
    def find_all_occurrences(df, subset=None) -> pd.DataFrame
```

## 9. Wartości odstające

### `core/outlier_detector.py`

```python
@dataclass(frozen=True)
class IQRResult:
    column: str
    q1: float
    q3: float
    iqr: float
    lower_bound: float
    upper_bound: float
    outlier_count: int
    total_values: int
    outlier_indices: list[Any]
    outlier_values: list[float]
    is_constant: bool
    factor: float
    @property
    def outlier_pct(self) -> float
    def as_dict(self) -> dict[str, Any]
    def summary(self) -> str

class IQRDetector:
    def __init__(self, factor: float = 1.5)
    def detect(df, column, factor=None) -> IQRResult
    @staticmethod
    def is_usable(df, column) -> bool
    def mask(df, result) -> pd.Series

class OutlierHandler:
    @staticmethod
    def mark(df, result, marker_column="is_outlier") -> CleaningResult
    @staticmethod
    def remove(df, result) -> CleaningResult
    @staticmethod
    def clip(df, result) -> CleaningResult
```

## 10. Audyt

### `core/audit_logger.py`

```python
@dataclass(frozen=True)
class AuditEntry:
    operation: str
    timestamp: datetime
    description: str = ""
    column: str | None = None
    parameters: dict[str, Any] = field(default_factory=dict)
    rows_before: int = 0
    rows_after: int = 0
    affected_rows: int = 0
    affected_values: int = 0
    def to_dict(self) -> dict[str, Any]
    def display_time(self) -> str

class AuditLogger:
    def __init__(self, clock: Callable[[], datetime] | None = None)
    def log(operation, *, description="", column=None, parameters=None,
            rows_before=0, rows_after=0, affected_rows=0,
            affected_values=0) -> AuditEntry
    def clear(self) -> None
    @property
    def entries(self) -> tuple[AuditEntry, ...]
    @property
    def is_empty(self) -> bool
    def __len__(self) -> int
    def to_dicts(self) -> list[dict[str, Any]]
    def to_dataframe(self) -> pd.DataFrame
    def export_json(self, path) -> Path
    def export_csv(self, path) -> Path

def export_entries(entries: Iterable[AuditEntry], path) -> Path
```

## 11. Sesja

### `core/session.py`

```python
class DataSession:
    def __init__(self, dataframe, metadata=None, clock=None)
    @property
    def original(self) -> pd.DataFrame       # głęboka kopia
    @property
    def working(self) -> pd.DataFrame        # głęboka kopia
    @property
    def dataframe(self) -> pd.DataFrame      # alias working
    @property
    def audit(self) -> AuditLogger
    @property
    def history(self) -> tuple[AuditEntry, ...]
    @property
    def rows(self) -> int
    @property
    def columns(self) -> int
    @property
    def is_modified(self) -> bool
    @property
    def dimensions(self) -> tuple[int, int]
    def stats(self) -> dict[str, Any]
    def apply(self, result: CleaningResult) -> pd.DataFrame
    def reset(self) -> pd.DataFrame
    def replace_working_without_audit(self, dataframe) -> None
```

`replace_working_without_audit` służy do testów i użycia wewnętrznego; nie
tworzy wpisu audytu.

## 12. Wizualizacja

### `visualization/chart_validator.py`

```python
AGREGATIONS = ("count", "mean", "sum", "median")

class ChartType(str, Enum):
    HISTOGRAM = "histogram"
    SCATTER = "scatter"
    BOX = "box"
    BAR = "bar"
    CORRELATION = "correlation"
    @property
    def label(self) -> str

@dataclass
class ChartSpec:
    chart_type: ChartType
    x: str | None = None
    y: str | None = None
    hue: str | None = None
    title: str = ""
    x_label: str = ""
    y_label: str = ""
    bins: int = 20
    aggregation: str = "count"
    top_n: int = 12
    def resolved_title(self) -> str
    def resolved_x_label(self) -> str
    def resolved_y_label(self) -> str
    def to_dict(self) -> dict[str, object]

def numeric_columns(dataframe) -> list[str]
def categorical_columns(dataframe) -> list[str]

class ChartValidator:
    def validate(dataframe, spec) -> ChartSpec
```

### `visualization/chart_factory.py`

```python
class ChartFactory:
    def __init__(self, validator: ChartValidator | None = None)
    def create(self, dataframe, spec: ChartSpec) -> Figure
    def describe(self, dataframe, spec: ChartSpec) -> str
```

### `visualization/correlation.py`

```python
CORRELATION_NOTE = "Korelacja nie oznacza przyczynowości."

@dataclass(frozen=True)
class CorrelationPair:
    column_a: str
    column_b: str
    coefficient: float
    strength: str
    @property
    def description(self) -> str

class CorrelationAnalyzer:
    def correlation_matrix(self, df, method="pearson", columns=None) -> pd.DataFrame
    def strong_pairs(self, df, threshold=0.5, method="pearson") -> list[CorrelationPair]
    @staticmethod
    def strength_label(coefficient: float) -> str
    def describe(self, df, threshold=0.5) -> str
```

## 13. Eksport

### `exporters/csv_exporter.py`

```python
ALLOWED_SEPARATORS = (",", ";", "\t", "|")

class CsvExporter:
    def export(self, dataframe, path, separator=",", encoding="utf-8",
               include_index=False) -> Path
```

### `exporters/chart_exporter.py`

```python
SUPPORTED_FORMATS = (".png", ".pdf", ".svg")

class ChartExporter:
    def export(self, figure, path, dpi=150, transparent=False) -> Path
```

### `exporters/report_exporter.py`

```python
class ReportExporter:
    def export_audit(self, source: AuditLogger | Iterable[AuditEntry], path) -> Path
    def export_audit_json(self, source, path) -> Path
    def export_audit_csv(self, source, path) -> Path
    def export_profile_report(self, profile, path,
                              dataset_name="zbiór danych") -> Path
```

## 14. Interfejs graficzny

### `gui/main_window.py`

```python
class MainWindow(ctk.CTk):
    def __init__(self, session: DataSession | None = None)
    @property
    def has_dataset(self) -> bool
    @property
    def dataframe(self) -> pd.DataFrame | None
    def get_profile(self) -> DatasetProfile | None
    def get_issues(self) -> list[str]
    def dataset_changed(self) -> None
    def refresh_all(self) -> None
    def show_view(self, key: str) -> None
    def open_dataset_dialog(self) -> None
    def load_file(self, path, separator=None, encoding=None, blocking=False) -> None
    def export_current_csv(self) -> None
    def reset_dataset(self) -> None
    def notify(self, message: str, kind: str = "info") -> None
    def show_error(self, message: str | Exception) -> None
    def confirm(self, title: str, message: str) -> bool
```

Klucze widoków: `dashboard`, `data`, `quality`, `cleaning`, `visualization`,
`history`.

### Komponenty

| Klasa | Najważniejsze API |
| --- | --- |
| `Sidebar` | `set_active(key)`, atrybut `active` |
| `Header` | `update_dataset(metadata, rows, columns, modified)`, `set_loading(bool)` |
| `StatCard` | `set_value(value, subtitle=None)` |
| `DataTable` | `set_dataframe`, `set_rows`, `clear`, `selected_index`, `selected_values()` |
| `ChartCanvas` | `show_figure(figure)`, `clear()`, `figure`, `has_figure` |
| `Toast` | `show(message, kind="info", duration_ms=4200)`, `hide()` |

### Widoki

Wszystkie dziedziczą po `BaseView` i implementują `refresh()` oraz
`on_show()`. Klasa bazowa udostępnia `make_card`, `require_dataset`,
`handle_error` i `run_guarded`.
