# KUEPER Node Bootstrap v0.1.0
Erstfassung: 2026-12-26 | Letzte Überarbeitung: 2026-12-27 | Status: Installationsdateien verifiziert, physischer Boot-Test offen; Provisionierung weiterhin Entwurf.
Referenzen: Ecosystem #193 (Infrastruktur), #194 (Broker-Gate), #136 (CI), #174 (Sicherheit).

## Umfang und Reihenfolge
Dieses Verzeichnis ist der erste, nicht ausführend provisionierende Baustein der reproduzierbaren Node-Installation. Die offizielle Windows-11-Multi-Edition-ISO bleibt unverändert (Pro ist Image-Index 5); für das FAT32-Testmedium wird install.wim mit DISM in drei SWM-Dateien geteilt; keine Microsoft-Binärdateien im Repository, keine Images vom angemeldeten Node-01.
1. Offizielle amd64-ISO passend zur Sprache de-DE separat beziehen und SHA-256/Edition/Lizenz verifizieren; keine Umgehung von TPM/Secure Boot oder Hardwareanforderungen.
2. `Autounattend.de-DE.template.xml` mit Windows System Image Manager (ADK, exaktes Installationsimage) validieren. Erst nach Freigabe als `Autounattend.xml` auf Testmedium legen. Es setzt nur WinPE-Sprache/Tastaturlayout; Datenträger, Edition, Lizenz, Konto und OOBE bleiben interaktiv. Keine automatische Löschung, kein Autologin. Zuerst Test-VM mit leerer Wegwerfplatte.
3. Auf separat installierter Testmaschine den read-only Preflight interaktiv starten, z. B. `powershell -NoProfile -File .\Invoke-NodePreflight.ps1 -NodeId kueper-node-02 -Role asset`. Er gibt ausschließlich JSON aus. Fehlende TPM-/Secure-Boot-Auskunft ist unbekannt, kein Freigabenachweis. Auswertung und Hardware-/Lizenzprüfung bleiben manuell.
4. Das Manifest enthält **nur beobachtete Referenzversionen**, keine Installationsfreigaben. Jedes konkrete Vendor-Artefakt, SHA-256/Signatur, Architektur und Freigabe erneut prüfen. FFmpeg-Hash referenziert den geprüften ZIP-Build aus #193, kein automatisch passender Download. Fehlende Hashes blockieren späteren Installer. Keine dort eingebetteten Konten, Enrollment-Codes, persönlichen Windows-Profile, API-Keys, Bot-Tokens, Supabase-Schlüssel oder SSH-Keys.
5. Individuelle Einrichtung von SentinelX als Dienst nach OS-Setup und separater Freigabe. Unique Node-ID, keine aus Node-01 geklonte Agentidentität. Dienste unter minimal privilegierter dedizierter Identität, geschützter Codebereich getrennt von Daten. Keine produktiven Runner/Worker ohne Netzwerkisolation und #194.
6. Firmware Restore after AC loss je Hardware lokal prüfen; nicht remote blind ändern. Energiesparmodus, Updates/Wartungsfenster, Recovery und Health/Drain erst nach vorab geprüfter Installation konfigurieren. Kontrollierter Neustart, offline GLB/Video-Prüfung, Restore auf Ersatzhardware; keine Stromunterbrechung ohne Anwesenheit.
7. Node-02 zunächst per physischem USB/Testmedium. PXE erst in separatem LAB-VLAN mit kontrolliertem Deployment. Linux-Image für CPU/GPU-Worker als späteres rollenbasiertes Profil, dieselbe zentrale Queue.

## Microsoft-Dokumentation
- https://learn.microsoft.com/windows-hardware/manufacture/desktop/windows-setup-automation-overview
- https://learn.microsoft.com/en-us/windows-hardware/customize/desktop/unattend/microsoft-windows-international-core-winpe-uilanguage
- https://learn.microsoft.com/en-us/windows-hardware/manufacture/desktop/sysprep--generalize--a-windows-installation?view=windows-11

## Grenzen
ISO und USB-Dateien sind verifiziert (siehe Mediennachweis unten), aber kein Boot-Test, kein autonomer Installer, kein ADK-/WSIM-Test. Node-01 bleibt produktiv; keine Netzwerkbereitstellung, keine Secrets, keine API-Aufrufe. Manifest und XML werden offline strukturell validiert; WSIM-/Windows-Validierung ist vor Nutzung eines Antwortfiles erforderlich. Das reine Installationsmedium enthält kein Antwortfile. Die RAM-Angaben sind Empfehlungen, keine alleinige Eignungsprüfung.


## Mediennachweis 2026-12-27
- Microsoft-ISO de-DE x64, 9.052.962.816 Bytes, SHA-256 siehe Manifest; Image-Index 5: Windows 11 Pro, EditionId Professional, Version 10.0.26300.9457, Sprache de-DE (lokal via Get-WindowsImage gelesen).
- USB FAT32/MBR, 1.064 kopierte Basisdateien per SHA-256 gegen ISO geprüft; DISM Split-Image auf SSD mit /CheckIntegrity Exit 0, drei SWM-Dateien anschließend per SHA-256 gegen SSD-Staging geprüft. Ursprüngliches Server-ISO gesichert, anderer USB unverändert. Keine Microsoft-Binärdateien im Repository.
- Das Medium KUEPERBOOT enthält ausschließlich die Windows-Installationsdateien, kein Autounattend, kein eingebettetes Konto oder Enrollment. Der physische UEFI-Boot-Test ist offen.
- Node-02: zunächst an separat freigegebener Testhardware vom USB starten, nur bis zum Windows-Setup-Sprachauswahlbildschirm. Nicht die produktive Node-01 booten, keinen Datenträger löschen oder Installation beginnen, bevor Zielhardware, Lizenz und Backup geprüft sind. Bei vorhandenem Windows ist auch eine normale individuelle Provisionierung möglich.
- Weder Bootfähigkeit noch Provisionierungsfreigabe werden aus Prüfsummen allein abgeleitet.

## NOXIA Test-Node Pilot – 27.12.2026
- Node-01 HP Mini: 15.8 GiB RAM (11.2 GiB frei bei Prüfung), C: 395.8 GiB frei. Node.js v24.24.0 ZIP portabel unter KUEPER tools, offizieller SHA-256 im Manifest, Authenticode node.exe gültig (OpenJS Foundation), npm 11.21.3. Kein globaler PATH und kein MSI, keine Änderung an den anderen Datenträgern. Referenz bleibt `ready=false` für automatische Provisionierung.
- GitHub HTTPS ohne Credentials verweigert privaten Checkout. Separate SSH-Identität am Node erzeugt, private Datei ausschließlich SYSTEM/Administratoren via NTFS-ACL; GitHub-Host-Key aus offizieller Dokumentation gepinnt. Benutzer muss öffentlichen Schlüssel als **Read-only Deploy Key** für `noxiagame` hinzufügen; nicht Allow write access. Keine Schlüsselwerte im Git. Deploy-Key bei Außerbetriebnahme widerrufen.
- Vor Freischaltung wurde ein geprüfter 10-Dateien-Snapshot aus NOXIA-Entwurf #1727, Commit `da6bae32440af49d17efdf961b1d99bc586cdd1b`, übertragen. 9 WebP-Dateien + visuelles Profil gegen Git-Blob-SHA geprüft, ZIP und Einzeldateien SHA-256 geprüft. Einmaliger Task `KUEPER-NOXIA-Map-Smoke-v010` unter LocalService (SID S-1-5-19), ohne Login, Code lesbar, Ergebnisverzeichnis beschreibbar, keine Trigger; 110 native Node-Prüfungen bestanden, 0 Exitcode. Kein vollständiger Checkout oder Vitest/Browser-Test, keine externen Dependencies oder Produktionskonfiguration, keine API-Nutzung. Receipt und Snapshot auf Node-01. Das Netz ist noch nicht isoliert; keine produktiven Runner oder externen Agenten freigeben.
- Nach Aktivierung: fetch-only mit gepinntem Host-Key und exaktem Commit; Schlüssel getrennt vom Testprozess; keine Ausführung von Repo-Code als SYSTEM. pnpm-Version bestehender CI prüfen, Lockfile und Integrity verifizieren, Lifecycle-Skripte standardmäßig unterbinden. Erst nach geprüfter Isolation und ohne Produktionssecrets vollständige Tests/Browser-Preview, keine öffentlich erreichbare Schnittstelle. Bestehende Queue- und Broker-Gates #194 gelten unverändert.
