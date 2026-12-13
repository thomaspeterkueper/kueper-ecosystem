#!/usr/bin/env bash
# tools/vercel-ignore-build.sh
# Erstellt: 13.12.2026 – Kostensenkung (Thomas, 13.12.2026).
#
# Vercel ruft dieses Skript vor jedem Build auf (vercel.json: ignoreCommand).
#   Exit 0 = Build überspringen, Exit 1 = bauen.
#
# Die App liest Register, Research, External Tasks und Status zur Laufzeit über
# die GitHub-API (app/api/*). Änderungen an diesen Daten brauchen deshalb keinen
# neuen Build. Gebaut wird nur, wenn sich etwas geändert hat, das in den Build
# eingeht: App-Code, Konfiguration und Abhängigkeiten.
#
# Verglichen wird mit dem zuletzt erfolgreich gebauten Commit dieses Branches
# (VERCEL_GIT_PREVIOUS_SHA). Im Zweifel wird gebaut.
#
# Wer der App einen neuen Quellordner gibt (z. B. components/), trägt ihn unten ein.

if [ -z "$VERCEL_GIT_PREVIOUS_SHA" ]; then
  echo "Kein Vergleichs-Commit bekannt: Build läuft."
  exit 1
fi

if ! git cat-file -e "$VERCEL_GIT_PREVIOUS_SHA^{commit}" 2>/dev/null; then
  echo "Vergleichs-Commit nicht im Klon vorhanden: Build läuft."
  exit 1
fi

# Build-relevant: App-Ordner, alle Dateien im Wurzelverzeichnis außer Markdown
# (package.json, Lockfile, next.config.mjs, tsconfig.json, vercel.json …) und
# dieses Skript selbst.
if git diff --quiet "$VERCEL_GIT_PREVIOUS_SHA" HEAD -- \
  app lib components public styles \
  ':(glob)*' \
  ':(exclude,glob)*.md' \
  tools/vercel-ignore-build.sh; then
  echo "Nur Daten/Doku geändert (werden zur Laufzeit gelesen): Build wird übersprungen."
  exit 0
fi

echo "Build-relevante Änderungen gefunden: Build läuft."
exit 1
