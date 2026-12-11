# threema-multiabc – mehrere Threema-Apps in einem Android-Profil

Dieses Repo baut aus dem offiziellen Threema-Quellcode
([threema-ch/threema-android](https://github.com/threema-ch/threema-android), AGPL-3.0)
zusätzliche Threema-Apps mit eigenem Paketnamen. Sie laufen parallel zur normalen Threema-App
(Play oder Shop) im selben Android-Profil.

| App | Paketname | Icon-Hintergrund | Updates |
|---|---|---|---|
| Threema (Play/Shop) | `ch.threema.app` | schwarz | Play Store / Shop |
| Threema A | `ch.threema.app.libre.a` | blau | dieses Repo → Obtainium |
| Threema B | `ch.threema.app.libre.b` | rot | dieses Repo → Obtainium |
| Threema C | `ch.threema.app.libre.c` | gelb | dieses Repo → Obtainium |

Jede selbst gebaute App braucht einen eigenen **Threema-Shop-Lizenzschlüssel**.

## So funktioniert's

```
 täglich                    PR "Update Threema X → Y"          Merge (du oder automatisch)
 Auto-Update  ──────────►   upstream.env angehoben   ───────►  Build and release
 prüft neue Threema-Tags    Patch vorab getestet               3 APKs parallel, signiert,
                                                               Update-Prüfung, GitHub-Release
                                                                        │
                                                                        ▼
                                                               Obtainium auf dem Handy
```

- **Kein Fork, kein Merge**: Das Repo enthält nur Konfiguration und Skripte. Der Threema-Code wird beim Build
  in der Version aus `upstream.env` geholt und mit drei Zeilen gepatcht. Dadurch gibt es keine Merge-Konflikte.
- **Versionen sind nachvollziehbar**: Jede Threema-Version ist ein Commit in `upstream.env`. Ein Rollback ist ein `git revert`.
- **Sicherheitsnetz**: Vor dem Veröffentlichen prüft `scripts/check_upgrade.sh` für jede App gegen das letzte Release
  dieselbe Signatur, denselben Paketnamen und einen nicht kleineren versionCode. Ein Release, das sich auf dem Handy
  nicht als Update installieren ließe, wird gar nicht erst veröffentlicht.
- **Alles oder nichts**: Schlägt ein Build fehl, gibt es kein Release. So bleiben alle Apps auf demselben Stand.

## Dateien

| Datei | Zweck |
|---|---|
| `upstream.env` | gepinnte Threema-Version (`UPSTREAM_TAG`) |
| `variants.json` | die Apps: `id` (Paketnamen-Endung), `name`, `icon_bg` |
| `scripts/patch_libre_clone.py` | setzt Paketnamen, Namen, Medienordner und Icon-Farbe |
| `scripts/check_upgrade.sh` | Update-Kompatibilitätsprüfung |
| `.github/workflows/auto-update.yml` | täglich neue Threema-Version suchen → PR |
| `.github/workflows/build.yml` | bauen, signieren, prüfen, Release |

## Einrichtung (einmalig)

1. **Privates** Repo `threema-multiabc` auf GitHub anlegen und diese Dateien hochladen (inkl. `.github/`).
2. **Signaturschlüssel** erzeugen. Er gilt für alle Apps. Bewahre ihn sicher auf (z. B. im Passwortmanager),
   denn ohne ihn sind keine Updates mehr möglich:
   ```
   keytool -genkeypair -v -keystore release.jks -alias threema-multiabc \
     -keyalg RSA -keysize 4096 -validity 20000
   base64 -w0 release.jks > release.jks.b64        # macOS: base64 -i release.jks -o release.jks.b64
   ```
3. Unter **Settings → Secrets and variables → Actions → Secrets** anlegen:
   - `KEYSTORE_BASE64`: Inhalt von `release.jks.b64`
   - `KEYSTORE_PASSWORD`
   - `KEY_ALIAS`: `threema-multiabc`
   - `KEY_PASSWORD`
   - `ARCHIVE_PASSWORD`: langes Zufallspasswort (mind. 16 Zeichen). Damit werden die APKs
     verschlüsselt (7z, AES-256), bevor sie irgendwo abgelegt werden. Das Repo darf deshalb öffentlich sein.
4. Unter **Settings → Actions → General → Workflow permissions**:
   „Read and write permissions“ und **„Allow GitHub Actions to create and approve pull requests“** aktivieren.
5. Optional unter **Settings → Secrets and variables → Actions → Variables**: `AUTO_MERGE` = `true`.
   Dann werden Updates ohne PR direkt gebaut. Ohne diese Variable gibst du jedes Update per Merge frei.
6. **Actions → Build and release → Run workflow** starten. Der erste Lauf dauert grob 30–90 Minuten.
7. Auf dem Handy [Obtainium](https://github.com/ImranR98/Obtainium) installieren. Für ein privates Repo in
   Obtainium unter *Einstellungen → GitHub* einen Token hinterlegen
   (Fine-grained Token, nur dieses Repo, *Contents: Read-only*).
8. In Obtainium **für jede App** die Repo-URL hinzufügen, jeweils mit eigenem
   **„Filter APKs by regular expression“**: `libre\.a-`, `libre\.b-`, `libre\.c-`.
   Die APKs heißen `ch.threema.app.libre.a-<Version>.apk` usw.
9. Apps installieren, Shop-Lizenzschlüssel eingeben, ID anlegen oder per Threema Safe wiederherstellen.
10. Für alle Threema-Apps die Akkuoptimierung abschalten.

## APKs herunterladen und verteilen

Im Release liegen nur verschlüsselte Archive `ch.threema.app.libre.<id>-<version>.apk.7z`.
Herunterladen, mit [7-Zip](https://www.7-zip.org) und `ARCHIVE_PASSWORD` entpacken, die APK verteilen
(z. B. per MDM). Ohne Passwort sind weder Inhalt noch Dateinamen im Archiv lesbar.

## Alltag

- **Neues Threema-Update**: Du bekommst einen PR (GitHub benachrichtigt dich per Mail/App). Mergen, und der Build startet.
  Passt der Patch nicht mehr zur neuen Version, schlägt der Auto-Update-Workflow fehl und du bekommst eine Fehler-Mail.
  Deine installierten Apps bleiben dann einfach auf der alten Version.
- **App hinzufügen**: Eintrag in `variants.json` ergänzen und committen. Der Build startet automatisch.
- **Name oder Icon-Farbe ändern**: `name` bzw. `icon_bg` in `variants.json` ändern. Es entsteht ein Release `…-r2`,
  das Obtainium als Update anbietet.
- **Niemals** die `id` einer installierten App ändern. Eine neue `id` ist eine neue, leere App.
- **Rollback**: Commit in `upstream.env` reverten. Achtung: Android erlaubt kein Downgrade auf einen kleineren
  versionCode. Die Update-Prüfung bricht in dem Fall bewusst ab.

## Hinweise

- Das ist nicht offiziell von Threema unterstützt. Lizenzbedingungen des Shop-Schlüssels selbst prüfen.
- Threema veröffentlicht den Quellcode mit jedem öffentlichen Release (keine Betas).
  Updates kommen also kurz nach dem offiziellen Release.
- Die Builds nutzen Threemas eigenes reproduzierbares Docker-Build-Skript (`scripts/build-release.sh`, Variante `libre_private`).
