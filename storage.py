"""Data storage.

Two backends with the same interface:
  * GoogleSheetsStorage — use this when deployed (Streamlit Cloud wipes local
    files whenever the app restarts, so local CSVs WILL be lost there).
  * LocalCSVStorage     — for testing on your own machine.

Three tables:
  assignments   one row when a participant is randomized (used for balancing)
  messages      one row per chat message (written live, so nothing is lost on dropout)
  participants  one row per completed participant (demographics + survey)
"""

import csv
import os
import threading

import config

ASSIGNMENT_COLS = ["participant_id", "condition", "assigned_at", "prolific_pid", "study_id", "session_id"]

MESSAGE_COLS = ["participant_id", "condition", "turn", "role", "content", "timestamp", "seconds_since_start"]

PARTICIPANT_COLS = (
    ["participant_id", "condition", "prolific_pid", "study_id", "session_id",
     "consent_at", "chat_started_at", "chat_ended_at", "completed_at",
     "n_user_messages", "age", "gender", "ai_use_freq"]
    + [key for key, _ in config.AR_ITEMS]
    + [config.ATTENTION_ITEM[0], "attn_passed", "ar_mean"]
    + [key for key, _, _ in config.MANIP_ITEMS]
    + [key for key, _ in config.MANIP_LIKERT]
    + ["open_feedback"]
)

TABLES = {
    "assignments": ASSIGNMENT_COLS,
    "messages": MESSAGE_COLS,
    "participants": PARTICIPANT_COLS,
}


class LocalCSVStorage:
    _lock = threading.Lock()

    def __init__(self, folder: str = "data"):
        self.folder = folder
        os.makedirs(folder, exist_ok=True)
        for name, cols in TABLES.items():
            path = self._path(name)
            if not os.path.exists(path):
                with open(path, "w", newline="", encoding="utf-8") as f:
                    csv.writer(f).writerow(cols)

    def _path(self, table: str) -> str:
        return os.path.join(self.folder, f"{table}.csv")

    def _append(self, table: str, row: dict):
        cols = TABLES[table]
        with self._lock, open(self._path(table), "a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([row.get(c, "") for c in cols])

    def count_assignments(self) -> dict:
        counts = {c: 0 for c in config.CONDITIONS}
        with self._lock, open(self._path("assignments"), newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["condition"] in counts:
                    counts[r["condition"]] += 1
        return counts

    def log_assignment(self, row: dict):
        self._append("assignments", row)

    def log_message(self, row: dict):
        self._append("messages", row)

    def log_participant(self, row: dict):
        self._append("participants", row)


class GoogleSheetsStorage:
    """Needs a Google service account. See README → 'Google Sheets setup'."""

    def __init__(self, service_account_info: dict, spreadsheet_key: str):
        import gspread
        gc = gspread.service_account_from_dict(dict(service_account_info))
        self.sh = gc.open_by_key(spreadsheet_key)
        self.ws = {}
        existing = {ws.title: ws for ws in self.sh.worksheets()}
        for name, cols in TABLES.items():
            ws = existing.get(name) or self.sh.add_worksheet(title=name, rows=1000, cols=len(cols))
            if ws.row_values(1) != cols:
                ws.update([cols], "A1")
            self.ws[name] = ws

    def _append(self, table: str, row: dict):
        cols = TABLES[table]
        self.ws[table].append_row([_cell(row.get(c, "")) for c in cols],
                                  value_input_option="RAW")

    def count_assignments(self) -> dict:
        counts = {c: 0 for c in config.CONDITIONS}
        for cond in self.ws["assignments"].col_values(2)[1:]:
            if cond in counts:
                counts[cond] += 1
        return counts

    def log_assignment(self, row: dict):
        self._append("assignments", row)

    def log_message(self, row: dict):
        self._append("messages", row)

    def log_participant(self, row: dict):
        self._append("participants", row)


def _cell(v):
    # Sheets cells max out at 50k chars; also avoid None.
    if v is None:
        return ""
    if isinstance(v, str):
        return v[:49000]
    return v


def get_storage(secrets) -> "LocalCSVStorage | GoogleSheetsStorage":
    """Use Google Sheets if credentials are configured, otherwise local CSV."""
    try:
        if "gcp_service_account" in secrets and "SHEET_KEY" in secrets:
            return GoogleSheetsStorage(secrets["gcp_service_account"], secrets["SHEET_KEY"])
    except Exception as e:  # surface config problems instead of silently losing data
        raise RuntimeError(f"Google Sheets storage is configured but failed to connect: {e}") from e
    return LocalCSVStorage()
