# KUEPER Node Bootstrap v0.1.0
Erstfassung / letzte Überarbeitung: 2026-12-26 | Status: Entwurf, kein Installationsmedium.
Referenzen: Ecosystem #193 (Infrastruktur), #194 (Broker-Gate), #136 (CI), #174 (Sicherheit).

## Umfang und Reihenfolge
Dieses Verzeichnis ist der erste, nicht ausführend provisionierende Baustein der reproduzierbaren Node-Installation. Windows-Installationsmedium bleibt eine unveränderte offizielle Windows-11-Pro-ISO; keine Microsoft-Binärdateien im Repository, keine Images vom angemeldeten Node-01.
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
Noch keine ISO, kein Bootstick, kein Installer, kein ADK-/PowerShell-Livetest in diesem Entwurf. Keine Änderungen an Node-01, keine Netzwerkbereitstellung, keine Secrets, keine API-Aufrufe. Manifest und XML werden offline strukturell validiert; echte WSIM-/Windows-Validierung ist vor einem Boot erforderlich. Die RAM-Angaben sind Empfehlungen, keine alleinige Eignungsprüfung.
