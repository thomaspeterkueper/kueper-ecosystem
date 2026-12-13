#!/usr/bin/env python3
"""Ersatzprüfung für einen übersprungenen Check „Supabase Preview“.

Vergleicht neue Datenbankzugriffe eines PR mit dem Schema aus den Migrationen
auf dem Ziel-Branch. Im Zweifel wird blockiert: Alles, was sich nicht
eindeutig auflösen lässt, ist ein Befund. Regeln und Grenzen:
docs/operations/merge-gate-schema-compat.md
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

CODE = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".mts", ".cjs", ".cts")
TEST = re.compile(r"(\.test\.|\.spec\.|/__tests__/|^tests/)")
WORKFLOW = re.compile(r"^\.github/workflows/[^/]+\.ya?ml$")


def ci_workflow_findings(path: str, old: str, new: str, exemption: dict | None) -> list[str] | None:
    """Ausnahme für reine CI-Workflow-Änderungen (Thomas, 13.12.2026).

    None: Die Ausnahme greift nicht, der Pfad bleibt geschützt.
    []: Erlaubt – eine Workflow-Datei unter .github/workflows/, die weder vorher
        noch nachher Produktionsbezug hat (Secrets, Schreibrechte, Deployment,
        Datenbankzugriff, privilegierte Trigger).
    Sonst: Befunde, die blockieren.
    """
    if not exemption or not WORKFLOW.match(path):
        return None
    if not new.strip():
        if not exemption.get("allow_deletions"):
            return [f"{path}: Workflow gelöscht (braucht Freigabe)"]
    problems = []
    for pattern in exemption.get("forbidden_patterns") or []:
        rx = re.compile(pattern, re.I | re.M)
        for label, text in (("neu", new), ("bisher", old)):
            hit = rx.search(text)
            if hit:
                problems.append(f"{path}: Produktionsbezug ({label}): {hit.group(0)[:60]}")
                break
    return problems


# ── Hilfen ────────────────────────────────────────────────────────────────
def split_top(text: str, sep: str = ",") -> list[str]:
    """Trennt an sep außerhalb von Klammern und Anführungszeichen."""
    parts, depth, start, quote, i = [], 0, 0, "", 0
    while i < len(text):
        c = text[i]
        if quote:
            if c == "\\":
                i += 1
            elif c == quote:
                quote = ""
        elif c in "'\"`":
            quote = c
        elif c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif c == sep and depth == 0:
            parts.append(text[start:i])
            start = i + 1
        i += 1
    parts.append(text[start:])
    return [p.strip() for p in parts if p.strip()]


def closing(text: str, start: int) -> int:
    """Index der schließenden Klammer zur Klammer bei start, sonst -1."""
    depth, i = 0, start
    while i < len(text):
        c = text[i]
        if c in "'\"":
            i += 1
            while i < len(text) and text[i] != c:
                i += 2 if text[i] == "\\" else 1
        elif c == "`":
            i += 1
            while i < len(text) and text[i] != "`":
                if text[i] == "\\":
                    i += 1
                elif text.startswith("${", i):
                    i = closing(text, i + 1)
                    if i < 0:
                        return -1
                i += 1
        elif text.startswith("//", i):
            i = text.find("\n", i)
            if i < 0:
                return -1
        elif text.startswith("/*", i):
            i = text.find("*/", i)
            if i < 0:
                return -1
            i += 1
        elif c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


# ── Schema aus Migrationen ────────────────────────────────────────────────
@dataclass
class Schema:
    # Spalten je Tabelle; None = Sicht oder nicht lesbar
    tables: dict[str, set[str] | None] = field(default_factory=dict)
    # Funktion -> Überladungen als (alle Parameter, Pflichtparameter)
    functions: dict[str, list[tuple[tuple[str, ...], frozenset[str]]]] = field(default_factory=dict)
    # (Tabelle, Zieltabelle, Constraint-Name, Spalte)
    links: set[tuple[str, str, str, str]] = field(default_factory=set)


IDENT = r'(?:"[^"]+"|[A-Za-z_]\w*)'
NAME = rf"({IDENT}(?:\.{IDENT})?)"
TABLE_WORDS = ("constraint", "primary", "unique", "foreign", "check", "exclude", "like")


def _public(name: str) -> str | None:
    parts = [p.strip('"') if p.startswith('"') else p.lower() for p in re.findall(IDENT, name)]
    if len(parts) == 2:
        return parts[1] if parts[0] == "public" else None
    return parts[0]


def _statements(sql: str) -> list[tuple[str, list[str]]]:
    """Anweisungen ohne Kommentare und Zeichenketten; $-Rümpfe getrennt."""
    out, buf, bodies, i = [], [], [], 0
    while i < len(sql):
        c = sql[i]
        if sql.startswith("--", i):
            i = sql.find("\n", i)
            if i < 0:
                break
            continue
        if sql.startswith("/*", i):
            end = sql.find("*/", i)
            i = len(sql) if end < 0 else end + 2
            continue
        if c == "'":
            j = i + 1
            while j < len(sql):
                if sql[j] == "'" and sql[j + 1:j + 2] == "'":
                    j += 2
                elif sql[j] == "'":
                    break
                else:
                    j += 1
            buf.append("''")
            i = j + 1
            continue
        tag = re.match(r"\$(?:[A-Za-z_]\w*)?\$", sql[i:i + 80]) if c == "$" else None
        if tag:
            end = sql.find(tag.group(0), i + len(tag.group(0)))
            end = len(sql) if end < 0 else end
            bodies.append(sql[i + len(tag.group(0)):end])
            buf.append(" $body$ ")
            i = end + len(tag.group(0))
            continue
        if c == ";":
            out.append(("".join(buf).strip(), bodies))
            buf, bodies = [], []
        else:
            buf.append(c)
        i += 1
    if "".join(buf).strip():
        out.append(("".join(buf).strip(), bodies))
    return out


def _params(text: str) -> tuple[tuple[str, ...], frozenset[str]]:
    names, required = [], []
    for part in split_top(text):
        words = part.split()
        mode = words[0].lower()
        if mode == "out":
            continue
        if mode in ("in", "inout", "variadic"):
            words = words[1:]
        name = words[0].strip('"')
        names.append(name)
        if not re.search(r"\bdefault\b|=", part, re.I):
            required.append(name)
    return tuple(names), frozenset(required)


def _drops(schema: Schema, stmt: str) -> None:
    for m in re.finditer(rf"\bdrop\s+(?:table|(?:materialized\s+)?view)\s+(?:if\s+exists\s+)?({IDENT}(?:\.{IDENT})?(?:\s*,\s*{IDENT}(?:\.{IDENT})?)*)", stmt, re.I):
        for name in split_top(m.group(1)):
            table = _public(name)
            schema.tables.pop(table, None)
            schema.links = {link for link in schema.links if table not in link[:2]}
    for m in re.finditer(rf"\bdrop\s+function\s+(?:if\s+exists\s+)?(.*)", stmt, re.I | re.S):
        for item in split_top(m.group(1)):
            head = re.match(rf"{NAME}\s*(\(.*\))?", item, re.S)
            if not head:
                continue
            fn = _public(head.group(1))
            if head.group(2) is None:
                schema.functions.pop(fn, None)
            else:
                count = len(split_top(head.group(2)[1:-1]))
                schema.functions[fn] = [f for f in schema.functions.get(fn, []) if len(f[0]) != count]


def _alter(schema: Schema, stmt: str, drops_only: bool) -> None:
    m = re.search(rf"\balter\s+(?:table|view)\s+(?:if\s+exists\s+)?(?:only\s+)?{NAME}\s+(.*)", stmt, re.I | re.S)
    table = _public(m.group(1)) if m else None
    if not m or table not in schema.tables:
        return
    for action in split_top(m.group(2)):
        columns = schema.tables.get(table)
        if x := re.match(rf"rename\s+to\s+({IDENT})", action, re.I):
            schema.tables[_public(x.group(1))] = schema.tables.pop(table)
            return
        if re.match(r"set\s+schema\b", action, re.I):
            schema.tables.pop(table)
            return
        if x := re.match(rf"rename\s+(?:column\s+)?(?!constraint\b)({IDENT})\s+to\s+({IDENT})", action, re.I):
            if columns is not None:
                columns.discard(_public(x.group(1)))
                columns.add(_public(x.group(2)))
        elif x := re.match(rf"drop\s+constraint\s+(?:if\s+exists\s+)?({IDENT})", action, re.I):
            schema.links = {link for link in schema.links if not (link[0] == table and link[2] == _public(x.group(1)))}
        elif x := re.match(rf"drop\s+(?:column\s+)?(?:if\s+exists\s+)?({IDENT})", action, re.I):
            if columns is not None:
                columns.discard(_public(x.group(1)))
            schema.links = {link for link in schema.links if not (link[0] == table and link[3] == _public(x.group(1)))}
        elif drops_only:
            continue
        elif re.match(r"add\s+(?:constraint|foreign|primary|unique|check|exclude)\b", action, re.I):
            _link(schema, table, action[3:].strip())
        elif x := re.match(rf"add\s+(?:column\s+)?(?:if\s+not\s+exists\s+)?({IDENT})\s", action, re.I):
            if columns is not None:
                columns.add(_public(x.group(1)))
            _link(schema, table, action, _public(x.group(1)))


def _link(schema: Schema, table: str, text: str, column: str = "") -> None:
    ref = re.search(rf"\breferences\s+{NAME}", text, re.I)
    target = _public(ref.group(1)) if ref else None
    if not target:
        return
    key = re.search(rf"foreign\s+key\s*\(\s*({IDENT})\s*\)", text, re.I)
    column = column or (_public(key.group(1)) if key else "")
    name = re.search(rf"\bconstraint\s+({IDENT})", text, re.I)
    schema.links.add((table, target, _public(name.group(1)) if name else f"{table}_{column}_fkey", column))


def parse_schema(migrations: list[str]) -> Schema:
    """Baut das public-Schema aus den Migrationen in Reihenfolge auf."""
    schema = Schema()
    for sql in migrations:
        for stmt, bodies in _statements(sql):
            if re.match(r"do\b", stmt, re.I):
                # DO-Blöcke können bedingt sein: nur Entfernungen zählen.
                for body in bodies:
                    for inner, _ in _statements(body):
                        _drops(schema, inner)
                        _alter(schema, inner, drops_only=True)
                continue
            if m := re.match(rf"create\s+(?:unlogged\s+)?table\s+(if\s+not\s+exists\s+)?{NAME}\s*(.*)", stmt, re.I | re.S):
                table = _public(m.group(2))
                if not table or table in schema.tables:
                    continue
                if not m.group(3).startswith("("):
                    schema.tables[table] = None
                    continue
                schema.tables[table] = set()
                end = closing(m.group(3), 0)
                for part in split_top(m.group(3)[1:end]):
                    if re.match(rf"(?:{'|'.join(TABLE_WORDS)})\b", part, re.I):
                        _link(schema, table, part)
                    else:
                        column = _public(re.match(IDENT, part).group(0))
                        schema.tables[table].add(column)
                        _link(schema, table, part, column)
            elif m := re.match(rf"create\s+(?:or\s+replace\s+)?(?:materialized\s+)?view\s+(?:if\s+not\s+exists\s+)?{NAME}", stmt, re.I):
                if table := _public(m.group(1)):
                    schema.tables[table] = None
            elif m := re.match(rf"create\s+(?:or\s+replace\s+)?function\s+{NAME}\s*\(", stmt, re.I):
                if fn := _public(m.group(1)):
                    params = _params(stmt[m.end():closing(stmt, m.end() - 1)])
                    known = schema.functions.setdefault(fn, [])
                    schema.functions[fn] = [f for f in known if f[0] != params[0]] + [params]
            elif re.match(r"drop\b", stmt, re.I):
                _drops(schema, stmt)
            elif re.match(r"alter\s+(?:table|view)\b", stmt, re.I):
                _alter(schema, stmt, drops_only=False)
    return schema


# ── Datenbankzugriffe im Code ─────────────────────────────────────────────
START = re.compile(r"\.\s*(from|rpc)\s*(?:<[^()]*?>)?\s*\(")
NO_DB = re.compile(r"(?:Array|Buffer|Object|Set|Map|Iterator|Observable|\w+Array)\s*\??\s*$")
COLUMN = {"eq", "neq", "gt", "gte", "lt", "lte", "in", "is", "like", "ilike", "contains", "containedBy", "overlaps", "order", "not", "filter", "textSearch"}
HARMLESS = {"limit", "range", "single", "maybeSingle", "returns", "overrideTypes", "throwOnError", "abortSignal"}
END = {"then", "catch", "finally"}
WRITE = {"insert", "update", "upsert", "delete"}
LOOSE = re.compile(r"(?<!classList)\.\s*(?:(?:select|or|" + "|".join(sorted(COLUMN)) + r")\s*\(\s*['\"`]|(?:insert|upsert)\s*\(|update\s*\(\s*\{|delete\s*\(\s*\)\s*\.)")
OTHER = re.compile(r"/rest/v1|\.\s*schema\s*\(\s*['\"]|\bstorage\s*\.\s*from\b|\bexecute_sql\b|\bpostgres\s*\(|new\s+(?:Pool|Client)\s*\(")


@dataclass(frozen=True)
class Chain:
    kind: str
    arg: str
    calls: tuple[tuple[str, str], ...]
    text: str


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def extract(code: str) -> tuple[list[Chain], list[str]]:
    """Abfrageketten und lose Zugriffe, die keiner Tabelle zuzuordnen sind."""
    chains, loose, spans, pos = [], [], [], 0
    while m := START.search(code, pos):
        pos = m.end()
        if m.group(1) == "from" and NO_DB.search(code[max(0, m.start() - 40):m.start()]):
            continue
        end = closing(code, m.end() - 1)
        if end < 0:
            loose.append(_norm(code[m.start():m.start() + 100]))
            continue
        arg, calls, cursor = code[m.end():end].strip(), [], end + 1
        while nxt := re.compile(r"(?:\s|//[^\n]*\n|/\*.*?\*/|!)*\??\.\s*(\w+)\s*(?:<[^()]*?>)?\s*\(", re.S).match(code, cursor):
            stop = closing(code, nxt.end() - 1)
            if stop < 0:
                calls.append(("?", ""))
                break
            if nxt.group(1) in END:
                break
            calls.append((nxt.group(1), code[nxt.end():stop].strip()))
            cursor = stop + 1
        spans.append((m.start(), cursor))
        chains.append(Chain(m.group(1), arg, tuple(calls), _norm(code[m.start():cursor])))
    for pattern in (LOOSE, OTHER):
        for m in pattern.finditer(code):
            if not any(a <= m.start() < b for a, b in spans):
                line_end = code.find("\n", m.end())
                loose.append(_norm(code[code.rfind("\n", 0, m.start()) + 1:line_end if line_end > 0 else len(code)]))
    return chains, loose


def _literal(text: str) -> str | None:
    text = text.strip().rstrip(",").strip()
    if len(text) >= 2 and text[0] in "'\"`" and text[-1] == text[0] and text[0] not in text[1:-1] and "${" not in text:
        return text[1:-1]
    return None


def _check_column(schema: Schema, table: str, column: str) -> str | None:
    column = column.split("::")[0].split("->")[0].strip()
    if "." in column:
        table, column = column.split(".", 1)
        if table not in schema.tables:
            return f"nicht auflösbar: {table}.{column}"
    columns = schema.tables[table]
    if columns is None:
        return f"Spalten der Sicht {table} nicht lesbar: {column}"
    return None if column in columns else f"Spalte fehlt: {table}.{column}"


def _check_select(schema: Schema, table: str, text: str) -> list[str]:
    problems = []
    for item in split_top(text):
        if item == "*":
            continue
        item = re.sub(r"^\w+\s*:(?!:)\s*", "", item)
        if embed := re.fullmatch(r"(?:\.\.\.)?(\w+)((?:!\w+)*)\s*\((.*)\)", item, re.S):
            target, inner = embed.group(1), embed.group(3)
            hints = [h for h in embed.group(2).split("!") if h and h not in ("inner", "left")]
            links = [x for x in schema.links if {x[0], x[1]} == {table, target}]
            if target not in schema.tables or not links or any(not any(h in x[2:] for x in links) for h in hints):
                problems.append(f"Verknüpfung nicht belegt: {table} → {item.split('(')[0]}")
            else:
                problems += _check_select(schema, target, inner)
        elif not re.fullmatch(r"\w+(?:\s*->>?\s*\w+)*(?:::\w+)?", item):
            problems.append(f"nicht auflösbar: select {item[:60]}")
        elif issue := _check_column(schema, table, item):
            problems.append(issue)
    return problems


def _check_rpc(schema: Schema, chain: Chain) -> list[str]:
    parts = split_top(chain.arg)
    fn = _literal(parts[0]) if parts else None
    if fn is None:
        return [f"nicht auflösbar: rpc({chain.arg[:60]})"]
    if not schema.functions.get(fn):
        return [f"Funktion fehlt: {fn}"]
    if any(name not in HARMLESS for name, _ in chain.calls):
        return [f"Ergebnisfilter nach rpc nicht auflösbar: {fn}"]
    given: set[str] = set()
    if len(parts) > 1:
        body = parts[1]
        if not (body.startswith("{") and closing(body, 0) == len(body) - 1):
            return [f"Parameter nicht auflösbar: {fn}"]
        for entry in split_top(body[1:-1]):
            key = re.match(r"""(['"]?)(\w+)\1\s*(?::|$)""", entry)
            if not key:
                return [f"Parameter nicht auflösbar: {fn}"]
            given.add(key.group(2))
    if any(given <= set(names) and required <= given for names, required in schema.functions[fn]):
        return []
    return [f"Parameter passen nicht: {fn}({', '.join(sorted(given))})"]


def check_chain(schema: Schema, chain: Chain) -> list[str]:
    if chain.kind == "rpc":
        return _check_rpc(schema, chain)
    table = _literal(chain.arg)
    if table is None:
        return [f"nicht auflösbar: from({chain.arg[:60]})"]
    if table not in schema.tables:
        return [f"Tabelle fehlt: {table}"]
    problems = []
    for name, arg in chain.calls:
        if name in WRITE:
            problems.append(f"neuer direkter Schreibzugriff: {table}.{name}")
        elif name == "select":
            parts = split_top(arg)
            text = _literal(parts[0]) if parts else "*"
            problems += [f"nicht auflösbar: {table}.select"] if text is None else _check_select(schema, table, text)
        elif name in COLUMN:
            parts = split_top(arg)
            column = _literal(parts[0]) if parts else None
            issue = f"nicht auflösbar: {table}.{name}" if column is None else _check_column(schema, table, column)
            if issue:
                problems.append(issue)
        elif name not in HARMLESS:
            problems.append(f"nicht auflösbar: {table}.{name}")
    return problems


def _definitions(code: str, ident: str) -> set[str]:
    """Textfenster hinter jeder Zuweisung oder Funktion dieses Namens."""
    pattern = rf"\bfunction\s+{ident}\b|(?<![\w.]){ident}\s*(?::[^=;\n]*)?=(?!=)"
    return {_norm(code[m.start():m.start() + 600]) for m in re.finditer(pattern, code)}


def _changed_inputs(chain: Chain, old: str, new: str) -> list[str]:
    """Unveränderter Zugriff, dessen Variablen (Spaltenliste, Zeile) sich geändert haben."""
    args = [chain.arg] + [arg for name, arg in chain.calls if name == "select" or name in WRITE]
    text = re.sub(r"'[^']*'|\"[^\"]*\"", "", " ".join(args))
    idents = sorted(set(re.findall(r"(?<![\w.])[A-Za-z_]\w*", text)))
    return [f"Eingabe geändert: {i} in {chain.text[:60]}" for i in idents if _definitions(new, i) - _definitions(old, i)]


def check_changes(schema: Schema, changes: list[tuple[str, str, str]], blocked_paths: list[str],
                  ci_exemption: dict | None = None) -> list[str]:
    """changes: (Pfad, alter Inhalt, neuer Inhalt). Leere Liste = verträglich.

    ci_exemption: reine CI-Workflow-Änderungen ohne Produktionsbezug sind kein
    geschützter Pfad (siehe ci_workflow_findings)."""
    problems, old_chains, old_loose = [], set(), set()
    old_code = "\n".join(c[1] for c in changes if c[0].endswith(CODE))
    new_code = "\n".join(c[2] for c in changes if c[0].endswith(CODE))
    for _, old, _ in changes:
        chains, loose = extract(old)
        old_chains |= {c.text for c in chains}
        old_loose |= set(loose)
    for path, old, new in changes:
        ci = ci_workflow_findings(path, old, new, ci_exemption)
        if ci is not None:
            problems += ci
            continue
        if any(path.startswith(p) for p in blocked_paths) or path.endswith(".sql"):
            problems.append(f"{path}: geschützter Pfad")
            continue
        if not path.endswith(CODE):
            if path.endswith((".py", ".sh")) and "supabase" in new.lower():
                problems.append(f"{path}: Skript mit Datenbankbezug")
            continue
        if TEST.search(path):
            continue
        chains, loose = extract(new)
        for chain in chains:
            if chain.text not in old_chains:
                problems += [f"{path}: {p}" for p in check_chain(schema, chain)]
            else:
                problems += [f"{path}: {p}" for p in _changed_inputs(chain, old_code, new_code)]
        problems += [f"{path}: nicht zuzuordnen: {x[:100]}" for x in loose if x not in old_loose]
    return list(dict.fromkeys(problems))
