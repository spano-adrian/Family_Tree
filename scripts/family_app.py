"""Local desktop editor for the SQLite family-history database."""

import sqlite3
import tkinter as tk
from contextlib import closing
from tkinter import messagebox, ttk
from pathlib import Path

if __package__:
    from .family_db import connect_database, default_database_path, initialize_database
    from .family_repository import (
        DATE_PRECISIONS,
        RESEARCH_STATUSES,
        add_citation,
        create_record,
        get_record,
        list_citations,
        list_records,
        update_citation,
        update_record,
    )
else:
    from family_db import connect_database, default_database_path, initialize_database
    from family_repository import (
        DATE_PRECISIONS,
        RESEARCH_STATUSES,
        add_citation,
        create_record,
        get_record,
        list_citations,
        list_records,
        update_citation,
        update_record,
    )


RECORD_TABS = {
    "people": {
        "title": "People",
        "columns": (
            ("person_id", "ID"),
            ("primary_name", "Name"),
            ("birth_date", "Birth date"),
            ("birth_place_id", "Birth place"),
            ("research_status", "Status"),
        ),
        "fields": (
            ("primary_name", "Primary name", "entry"),
            ("given_names", "Given names", "entry"),
            ("surname", "Surname", "entry"),
            ("name_variants", "Name variants", "entry"),
            ("sex_or_recorded_gender", "Sex / recorded gender", "entry"),
            ("birth_date", "Birth date", "entry"),
            ("birth_date_precision", "Birth date precision", "precision"),
            ("birth_place_id", "Birth place", "location"),
            ("death_date", "Death date", "entry"),
            ("death_date_precision", "Death date precision", "precision"),
            ("death_place_id", "Death place", "location"),
            ("notes", "Notes", "text"),
            ("research_status", "Research status", "status"),
        ),
    },
    "relationships": {
        "title": "Relationships",
        "columns": (
            ("relationship_id", "ID"),
            ("person_1_id", "Person 1"),
            ("person_2_id", "Person 2"),
            ("relationship_type", "Type"),
            ("research_status", "Status"),
        ),
        "fields": (
            ("person_1_id", "Person 1", "person"),
            ("person_2_id", "Person 2", "person"),
            ("relationship_type", "Relationship type", "entry"),
            ("start_date", "Start date (precision in notes)", "entry"),
            ("end_date", "End date (precision in notes)", "entry"),
            ("research_status", "Research status", "status"),
            ("notes", "Notes", "text"),
        ),
    },
    "events": {
        "title": "Events",
        "columns": (
            ("event_id", "ID"),
            ("person_id", "Person"),
            ("event_type", "Type"),
            ("event_date", "Date"),
            ("location_id", "Location"),
            ("research_status", "Status"),
        ),
        "fields": (
            ("person_id", "Person", "person"),
            ("event_type", "Event type", "entry"),
            ("event_date", "Event date", "entry"),
            ("date_precision", "Date precision", "precision"),
            ("location_id", "Location", "location"),
            ("description", "Description", "text"),
            ("research_status", "Research status", "status"),
        ),
    },
    "locations": {
        "title": "Locations",
        "columns": (
            ("location_id", "ID"),
            ("place_name", "Place"),
            ("modern_name", "Modern name"),
            ("country", "Country"),
            ("region", "Region"),
        ),
        "fields": (
            ("place_name", "Place name", "entry"),
            ("historical_name", "Historical name", "entry"),
            ("modern_name", "Modern name", "entry"),
            ("country", "Country", "entry"),
            ("region", "Region", "entry"),
            ("latitude", "Latitude", "entry"),
            ("longitude", "Longitude", "entry"),
            ("valid_from", "Valid from", "entry"),
            ("valid_to", "Valid to", "entry"),
            ("notes", "Notes", "text"),
        ),
    },
    "sources": {
        "title": "Sources",
        "columns": (
            ("source_id", "ID"),
            ("source_type", "Type"),
            ("title_or_description", "Title / description"),
            ("creator_or_archive", "Creator / archive"),
            ("reference_number", "Reference"),
        ),
        "fields": (
            ("source_type", "Source type", "entry"),
            ("title_or_description", "Title or description", "entry"),
            ("creator_or_archive", "Creator or archive", "entry"),
            ("collection", "Collection", "entry"),
            ("reference_number", "Reference number", "entry"),
            ("record_date", "Record date", "entry"),
            ("repository_or_url", "Repository or URL", "entry"),
            ("access_date", "Access date", "entry"),
            ("original_file_reference", "Original file reference", "entry"),
            ("page_or_image_reference", "Page or image reference", "entry"),
            ("transcription_status", "Transcription status", "entry"),
            ("reliability_notes", "Reliability notes", "text"),
        ),
    },
}

CITATION_KIND_LABELS = {
    "person": "Person",
    "event": "Event",
    "relationship": "Relationship",
}

RECORD_SINGULAR_LABELS = {
    "people": "Person",
    "relationships": "Relationship",
    "events": "Event",
    "locations": "Location",
    "sources": "Source",
}


def _choice_map(database_path: Path, table: str, id_field: str, label_field: str):
    with closing(connect_database(database_path)) as connection:
        rows = list_records(connection, table)
    choices = {}
    for row in rows:
        record_id = str(row[id_field])
        label = str(row.get(label_field) or record_id)
        choices[f"{record_id} | {label}"] = record_id
    return choices


class RecordDialog(tk.Toplevel):
    def __init__(
        self,
        parent,
        database_path: Path,
        table: str,
        record: dict[str, object] | None = None,
    ):
        super().__init__(parent)
        self.database_path = database_path
        self.table = table
        self.record = record
        self.result: str | None = None
        self.widgets = {}
        self.choice_maps = {}
        action = "Edit" if record else "Add"
        self.title(f"{action} {RECORD_SINGULAR_LABELS[table]}")
        self.geometry("700x720")
        self.transient(parent)
        self.grab_set()

        record_id = self._record_id()
        id_message = f"ID: {record_id}" if record_id else "ID will be assigned when saved."
        ttk.Label(self, text=id_message).pack(anchor="w", padx=12, pady=(12, 4))

        container = ttk.Frame(self)
        container.pack(fill="both", expand=True, padx=12, pady=4)
        canvas = tk.Canvas(container, highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        form = ttk.Frame(canvas)
        form.bind(
            "<Configure>",
            lambda _event: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        canvas_window = canvas.create_window((0, 0), window=form, anchor="nw")
        canvas.bind(
            "<Configure>",
            lambda event: canvas.itemconfigure(canvas_window, width=event.width),
        )
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        for row_number, (field, label, kind) in enumerate(RECORD_TABS[table]["fields"]):
            ttk.Label(form, text=label).grid(
                row=row_number, column=0, sticky="nw", padx=(0, 12), pady=5
            )
            widget = self._make_widget(form, field, kind)
            widget.grid(row=row_number, column=1, sticky="ew", pady=5)
            self.widgets[field] = widget
            form.columnconfigure(1, weight=1)

        ttk.Label(
            self,
            text="Blank optional fields are cleared when saved. Records cannot be deleted here.",
            wraplength=660,
        ).pack(anchor="w", padx=12, pady=4)
        buttons = ttk.Frame(self)
        buttons.pack(fill="x", padx=12, pady=10)
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="right")
        ttk.Button(buttons, text="Save", command=self._save).pack(
            side="right", padx=(0, 8)
        )

    def _record_id(self) -> str | None:
        if self.record is None:
            return None
        id_field = {
            "people": "person_id",
            "relationships": "relationship_id",
            "events": "event_id",
            "locations": "location_id",
            "sources": "source_id",
        }[self.table]
        return str(self.record[id_field])

    def _make_widget(self, parent, field: str, kind: str):
        value = "" if self.record is None else self.record.get(field)
        value = "" if value is None else str(value)
        if kind == "text":
            widget = tk.Text(parent, height=4, wrap="word")
            if value:
                widget.insert("1.0", value)
            return widget

        if kind in {"status", "precision"}:
            options = RESEARCH_STATUSES if kind == "status" else ("",) + DATE_PRECISIONS
            widget = ttk.Combobox(parent, values=options, state="readonly")
            widget.set(value or ("Possible" if kind == "status" else ""))
            return widget

        if kind in {"person", "location"}:
            table, id_field, label_field = (
                ("people", "person_id", "primary_name")
                if kind == "person"
                else ("locations", "location_id", "place_name")
            )
            choices = _choice_map(
                self.database_path, table, id_field, label_field
            )
            if value and value not in choices.values():
                choices[value] = value
            self.choice_maps[field] = choices
            widget = ttk.Combobox(
                parent,
                values=("",) + tuple(choices),
                state="readonly",
            )
            displayed = next(
                (label for label, record_id in choices.items() if record_id == value),
                "",
            )
            widget.set(displayed)
            return widget

        widget = ttk.Entry(parent)
        if value:
            widget.insert(0, value)
        return widget

    def _form_values(self) -> dict[str, object]:
        values = {}
        for field, widget in self.widgets.items():
            if isinstance(widget, tk.Text):
                value = widget.get("1.0", "end-1c")
            else:
                value = widget.get()
            if field in self.choice_maps:
                value = self.choice_maps[field].get(value, value)
            values[field] = value
        return values

    def _save(self) -> None:
        try:
            with closing(connect_database(self.database_path)) as connection:
                if self.record is None:
                    self.result = create_record(
                        connection, self.table, self._form_values()
                    )
                else:
                    self.result = self._record_id()
                    update_record(
                        connection,
                        self.table,
                        self.result,
                        self._form_values(),
                    )
        except (ValueError, sqlite3.Error) as exc:
            messagebox.showerror("Unable to save record", str(exc), parent=self)
            self.result = None
            return
        self.destroy()


class RecordTab(ttk.Frame):
    def __init__(self, parent, app, table: str):
        super().__init__(parent, padding=8)
        self.app = app
        self.table = table
        config = RECORD_TABS[table]
        self.columns = tuple(field for field, _label in config["columns"])
        self.tree = ttk.Treeview(
            self,
            columns=self.columns,
            show="headings",
            selectmode="browse",
        )
        for field, label in config["columns"]:
            self.tree.heading(field, text=label)
            self.tree.column(field, width=180, minwidth=90, stretch=True)
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<Double-1>", lambda _event: self.edit_record())

        buttons = ttk.Frame(self)
        buttons.pack(fill="x", pady=(8, 0))
        ttk.Button(buttons, text="Add", command=self.add_record).pack(side="left")
        ttk.Button(buttons, text="Edit selected", command=self.edit_record).pack(
            side="left", padx=8
        )
        ttk.Button(buttons, text="Refresh", command=self.refresh).pack(side="right")
        self.refresh()

    def refresh(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        with closing(connect_database(self.app.database_path)) as connection:
            rows = list_records(connection, self.table)
        for row in rows:
            self.tree.insert(
                "",
                "end",
                iid=str(row[self.columns[0]]),
                values=tuple(row.get(field) or "" for field in self.columns),
            )

    def _edit(self, record: dict[str, object] | None = None) -> None:
        dialog = RecordDialog(self, self.app.database_path, self.table, record)
        self.wait_window(dialog)
        if dialog.result:
            self.app.refresh_all()
            messagebox.showinfo("Saved", f"Record {dialog.result} was saved.")

    def add_record(self) -> None:
        self._edit()

    def edit_record(self) -> None:
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("Select a record", "Select a record to edit.")
            return
        with closing(connect_database(self.app.database_path)) as connection:
            record = get_record(connection, self.table, selection[0])
        if record is None:
            messagebox.showerror(
                "Record not found",
                "The selected record no longer exists. Refresh the list.",
            )
            return
        self._edit(record)


class CitationDialog(tk.Toplevel):
    def __init__(self, parent, database_path: Path, citation=None):
        super().__init__(parent)
        self.database_path = database_path
        self.citation = citation
        self.result = False
        self.title("Edit source link" if citation else "Add source link")
        self.geometry("620x430")
        self.transient(parent)
        self.grab_set()

        self.record_type = tk.StringVar()
        self.record_id = tk.StringVar()
        self.source_id = tk.StringVar()
        self.locator = tk.StringVar(
            value="" if citation is None else str(citation["locator"])
        )
        self.record_choices = {}
        self.source_choices = _choice_map(
            database_path, "sources", "source_id", "title_or_description"
        )

        form = ttk.Frame(self, padding=12)
        form.pack(fill="both", expand=True)
        self._label(form, 0, "Record type")
        type_values = tuple(CITATION_KIND_LABELS.values())
        self.type_widget = ttk.Combobox(
            form, values=type_values, state="readonly", textvariable=self.record_type
        )
        self.type_widget.grid(row=0, column=1, sticky="ew", pady=5)
        self.type_widget.bind("<<ComboboxSelected>>", self._refresh_record_choices)

        self._label(form, 1, "Record")
        self.record_widget = ttk.Combobox(
            form, state="readonly", textvariable=self.record_id
        )
        self.record_widget.grid(row=1, column=1, sticky="ew", pady=5)

        self._label(form, 2, "Source")
        self.source_widget = ttk.Combobox(
            form,
            values=tuple(self.source_choices),
            state="readonly",
            textvariable=self.source_id,
        )
        self.source_widget.grid(row=2, column=1, sticky="ew", pady=5)

        self._label(form, 3, "Page / image / entry locator")
        ttk.Entry(form, textvariable=self.locator).grid(
            row=3, column=1, sticky="ew", pady=5
        )

        self._label(form, 4, "Notes")
        self.notes_widget = tk.Text(form, height=5, wrap="word")
        self.notes_widget.grid(row=4, column=1, sticky="ew", pady=5)
        if citation and citation.get("notes"):
            self.notes_widget.insert("1.0", str(citation["notes"]))

        form.columnconfigure(1, weight=1)
        buttons = ttk.Frame(self, padding=(12, 0, 12, 12))
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="right")
        ttk.Button(buttons, text="Save", command=self._save).pack(
            side="right", padx=(0, 8)
        )

        if citation is None:
            self.record_type.set("Person")
            self.source_widget["values"] = tuple(self.source_choices)
            self._refresh_record_choices()
        else:
            kind = str(citation["record_type"])
            self.record_type.set(CITATION_KIND_LABELS[kind])
            self.type_widget.configure(state="disabled")
            self.source_widget.configure(state="disabled")
            self.record_widget.configure(state="disabled")
            self._refresh_record_choices()
            self.record_id.set(
                next(
                    (
                        label
                        for label, value in self.record_choices.items()
                        if value == citation["record_id"]
                    ),
                    str(citation["record_id"]),
                )
            )
            self.source_id.set(
                next(
                    (
                        label
                        for label, value in self.source_choices.items()
                        if value == citation["source_id"]
                    ),
                    str(citation["source_id"]),
                )
            )
        self._label(form, 5, "No links can be deleted in this editor.")

    @staticmethod
    def _label(parent, row: int, text: str) -> None:
        ttk.Label(parent, text=text).grid(
            row=row, column=0, sticky="nw", padx=(0, 12), pady=5
        )

    def _refresh_record_choices(self, _event=None) -> None:
        label_to_kind = {label: kind for kind, label in CITATION_KIND_LABELS.items()}
        kind = label_to_kind.get(self.record_type.get(), "person")
        table_config = {
            "person": ("people", "person_id", "primary_name"),
            "event": ("events", "event_id", "event_type"),
            "relationship": ("relationships", "relationship_id", "relationship_type"),
        }[kind]
        self.record_choices = _choice_map(
            self.database_path, *table_config
        )
        self.record_widget["values"] = tuple(self.record_choices)
        self.record_id.set("")

    def _save(self) -> None:
        label_to_kind = {label: kind for kind, label in CITATION_KIND_LABELS.items()}
        kind = label_to_kind.get(self.record_type.get())
        record_id = self.record_choices.get(self.record_id.get())
        source_id = self.source_choices.get(self.source_id.get())
        locator = self.locator.get().strip()
        notes = self.notes_widget.get("1.0", "end-1c")
        try:
            with closing(connect_database(self.database_path)) as connection:
                if self.citation is None:
                    if kind is None or record_id is None or source_id is None:
                        raise ValueError("Choose a record type, record, and source.")
                    add_citation(
                        connection,
                        kind,
                        record_id,
                        source_id,
                        locator,
                        notes,
                    )
                else:
                    update_citation(
                        connection,
                        str(self.citation["record_type"]),
                        str(self.citation["record_id"]),
                        str(self.citation["source_id"]),
                        str(self.citation["locator"]),
                        locator,
                        notes,
                    )
        except (ValueError, sqlite3.Error) as exc:
            messagebox.showerror("Unable to save source link", str(exc), parent=self)
            return
        self.result = True
        self.destroy()


class CitationTab(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=8)
        self.app = app
        self.tree = ttk.Treeview(
            self,
            columns=("record_type", "record_id", "source_id", "locator", "notes"),
            show="headings",
            selectmode="browse",
        )
        for field, label, width in (
            ("record_type", "Record type", 120),
            ("record_id", "Record ID", 120),
            ("source_id", "Source ID", 120),
            ("locator", "Locator", 220),
            ("notes", "Notes", 320),
        ):
            self.tree.heading(field, text=label)
            self.tree.column(field, width=width, minwidth=80, stretch=True)
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<Double-1>", lambda _event: self.edit_citation())

        buttons = ttk.Frame(self)
        buttons.pack(fill="x", pady=(8, 0))
        ttk.Button(buttons, text="Add source link", command=self.add_citation).pack(
            side="left"
        )
        ttk.Button(
            buttons, text="Edit selected", command=self.edit_citation
        ).pack(side="left", padx=8)
        ttk.Button(buttons, text="Refresh", command=self.refresh).pack(side="right")
        self.refresh()

    def refresh(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        with closing(connect_database(self.app.database_path)) as connection:
            citations = list_citations(connection)
        for index, citation in enumerate(citations):
            values = (
                CITATION_KIND_LABELS[str(citation["record_type"])],
                citation["record_id"],
                citation["source_id"],
                citation["locator"],
                citation["notes"] or "",
            )
            self.tree.insert("", "end", iid=str(index), values=values)

    def _edit(self, citation=None) -> None:
        dialog = CitationDialog(self, self.app.database_path, citation)
        self.wait_window(dialog)
        if dialog.result:
            self.app.refresh_all()
            messagebox.showinfo("Saved", "The source link was saved.")

    def add_citation(self) -> None:
        self._edit()

    def edit_citation(self) -> None:
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo("Select a source link", "Select a source link to edit.")
            return
        values = self.tree.item(selection[0], "values")
        kind = next(
            key for key, label in CITATION_KIND_LABELS.items() if label == values[0]
        )
        with closing(connect_database(self.app.database_path)) as connection:
            citations = list_citations(connection)
        citation = next(
            (
                item
                for item in citations
                if item["record_type"] == kind
                and item["record_id"] == values[1]
                and item["source_id"] == values[2]
                and item["locator"] == values[3]
            ),
            None,
        )
        if citation is None:
            messagebox.showerror(
                "Source link not found",
                "The selected source link no longer exists. Refresh the list.",
            )
            return
        self._edit(citation)


class FamilyTreeApp:
    def __init__(self, root: tk.Tk, database_path: Path):
        self.root = root
        self.database_path = database_path
        self.tabs = []
        root.title("Family Origins - Local Research Database")
        root.geometry("1120x760")

        ttk.Label(
            root,
            text=f"Local-only database: {database_path}",
            wraplength=1080,
        ).pack(anchor="w", padx=12, pady=8)
        notebook = ttk.Notebook(root)
        notebook.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        for table, config in RECORD_TABS.items():
            tab = RecordTab(notebook, self, table)
            self.tabs.append(tab)
            notebook.add(tab, text=config["title"])
        citations_tab = CitationTab(notebook, self)
        self.tabs.append(citations_tab)
        notebook.add(citations_tab, text="Source links")

    def refresh_all(self) -> None:
        for tab in self.tabs:
            tab.refresh()


def main() -> None:
    database_path = default_database_path()
    initialize_database(database_path)
    root = tk.Tk()
    FamilyTreeApp(root, database_path)
    root.mainloop()


if __name__ == "__main__":
    main()
