-- Defense in depth: Row Level Security für die Scheduler- und LLM-Budget-Tabellen.
-- Befund Supabase-Advisor (02.12.2026): RLS aus bei ecosystem.scheduler_runs,
-- scheduler_leases, llm_budget_policy, llm_invocations.
-- Prüfung 03.12.2026 (read-only): anon/authenticated haben weder Tabellenrechte noch
-- USAGE auf das Schema ecosystem; Zugriff läuft nur über SECURITY-DEFINER-Funktionen
-- (Owner, umgehen RLS ohne FORCE) und service_role (BYPASSRLS). Ohne Policies ändert
-- sich daher am Verhalten nichts; jeder künftige direkte Grant an anon/authenticated
-- bliebe gesperrt, bis eine Policy ihn ausdrücklich erlaubt.
-- Anwendung erst nach Bestätigung durch Thomas (Entscheidung 02.12.2026).

alter table ecosystem.scheduler_runs    enable row level security;
alter table ecosystem.scheduler_leases  enable row level security;
alter table ecosystem.llm_budget_policy enable row level security;
alter table ecosystem.llm_invocations   enable row level security;
