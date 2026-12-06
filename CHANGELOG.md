## [0.9.21.64] - 2026-12-06

### Added
- 🧠 **Goal System — Tweak-Endpoint `/api/goal/{id}/tweak`.** Objective/Budget/Mode/Sisyphus/Verification-Contract Revision über einen neuen Endpoint. Ziel: Tweak-Tab im GoalPanel.
- 🧠 **Goal System — Exposing token_budget/usage + sisyphus/verification_contract in `GET /api/goal/{id}`.** Dashboard und Tweak-Tab lesen jetzt die vollständige Goal-State.
- 🧠 **Goal System — Tweak-Tab in GoalPanel.** Objective/Budget/Sisyphus/Contract + Refresh/Repair-Actions im UI.
- 🧠 **Goal System — Wälbares auditor_model in Settings > Models.** `goal.auditor_model` wählbar, Fallback auf `chat.default_model`.
- 🧠 **Goal System — save_user_id & Duplikat-save.** user_id wird persistiert, Duplikat-`save_all_goals` entfernt.

### Fixed
- 🐛 **Goal System — Audit-Aufruf nutzt generate_text/auditor-model.** Ersetzt `Runtime.chat` / nicht existierende `llama-3.1-8b`. JSON-Braces im Audit-Prompt escaped.
- 🐛 **Goal System — Audit JSON-Parsing.** `extract_json`-Fallback für Robustheit bei malformed auditor responses.
- 🐛 **Goal System — Duplicate ledger entries.** `GoalLedger` duplicate-class entfernt; `save_all_goals` auto-detect dedupliziert; Snapshot-Fokus gegenueber post/unfocus-Sync.
- 🐛 **Goal System — Refresh-Snapshot.** Refresh schreibt jetzt tatsächliches Pool-Daten; Refresh preserves focused/unfocus-State.
- 🐛 **Goal System — Focus/Unfocus-State.** `_snapshot_focused` korrekt gesetzt/geleert; unfocused goal bleibt unfocused across loads.
- 🐛 **Goal System — reactive state.** `expandedGoals`/`activeTab`/`budgetStatus`/`auditResult` sind jetzt reactive states (statt inert derived).
- 🐛 **Goal System — fehlende Ledger event types.** focus/unfocus syncen `_snapshot_focused` + Ledger-Events.
- 🐛 **Goal System — Dispatch-Verdrahtung.** `GoalAutoContinueManager` erwartet state manager; Dispatcher übergibt DATA_DIR path + goal_id an `GoalScheduler`/`should_dispatch`/`record_run`.
- 🐛 **Goal System — audit API shape.** UI erhält `{approved, report}` statt der rohen Shape.
- 🐛 **Goal System — archives goal.** Status-Wechsel in `archived` evictet aus Pool; Snapshot persistiert nach Approval.
- 🐛 **Context — Rolling Threshold ignoriert.** Rolling mode löst Pi-Style genau an `context_window * percent_threshold` aus, nicht an classic threshold.

---

## [0.9.21.63] - 2026-11-28

### Fixed
- 🐛 **Context — Rolling Tail Keep.** `CHAT_COMPACT_KEEP_RECENT_TOKENS` hat bisher alle Messages nach dem Schwellenwert komplett gelöscht. Fix: Die letzten N Tokens (default 20.000) bleiben jetzt verbatim erhalten — keine Messages mehr gelöscht, Kontext bleibt vollständig.
- 🐛 **Context — Rolling Threshold Ignoriert.** Classic threshold war in rolling mode aktiv und hat vorzeitig compaction getriggert. Fix: Rolling mode ignoriert jetzt classic threshold komplett und nutzt stattdessen `context_window * percent_threshold` für die window resolution.
- 🐛 **Compaction — Rolling Window Resolution.** Rolling mode hat `context_window` nicht korrekt als Basis für den prozentualen Schwellenwert verwendet. Fix: `percent_threshold` (default 50%) wird jetzt als `% des context_window` ausgewertet.

---

## [0.9.21.62] - 2026-11-28

### Fixed
- 🐛 **Goal System — save_state() AttributeError behoben.** `GoalPersistence` hat keine `save_state()` Methode, sondern `save_all_goals()`. Ersetzt in `routers/goal.py` create_handler (Zeilen 166/170). Verhinderte 500-Fehler bei Goal-Erstellung.
- 🐛 **Goal Slash Command — handleSubmit interceptor fix.** `text?.startsWith('/goal')` war zu allgemein und fing `/goal-resume` etc. ab. Jetzt präzise: `text?.startsWith('/goal ') || text?.startsWith('/goal/')`.
- 🐛 **ProseMirror Token Edge Case.** `/goal` wurde als Special-Node gerendert — Tippen danach ergab `/goal/test` statt `/goal test`. Frontend-Build rebuildet und deployed.

### Added
- 🧠 **Goal System — E2E Browser Testing.** Alle Goal-Slash-Commands (`/goal`, `/goal-resume`, `/goal-pause`, `/goal-list`) browser-basiert verifiziert. API-Endpunkte: `POST /api/goal/create`, `POST /api/goal/resume`, `POST /api/goal/pause`, `GET /api/goal/all`, `GET /api/goal/active`, `POST /api/goal/complete`, `POST /api/goal/task/complete`.

---

voieh

---
## [0.9.21.60] - 2026-11-27

### Added
- 🧠 **Goal System — Revision Field & Optimistic Locking.** Jedes Goal erhält ein `revision` Feld (int) das bei jeder Mutation automatisch inkrementiert wird. `_save_goal_locked()` prüft den erwarteten revision-Wert und verwirft Konflikt-Erkennung mit `IntegrityError`. Verhindert Datenkorruption bei parallelen Schreibzugriffen auf dieselbe Goal-Datei.
- 🧠 **Goal System — Granulare Ledger Events.** Ledger protokolliert nun jedes Event einzeln (`goal_created`, `status_changed`, `budget_updated`, `task_completed`, `skip_requested`, `pause_requested`, `resume_requested`) anstatt nur den Status-Change. Alle Mutationen (pause/resume/complete/skip) schreiben explizite Ledger-Einträge mit Timestamp, User und Reason.
- 🧠 **Goal System — Scheduler mit Idle Backoff.** Automatischer Goal-Scheduler (`goal_scheduler.py`) prüft periodisch auf inaktive Goals und startet sie neu wenn Tasks nicht mehr laufen (idle backoff 30s). Persistiert State via JSON-Datei (`goals/state.json`), überlebt Restart. Integration im auto-continue endpoint: Scheduler wird vor Loop-Start initialisiert und nach Ende sauber beendet.

### Fixed
- 🐛 **Goal System — Deadlock in save_all_goals.** `_save_goal_locked()` hat den globalen `goal_file_lock` gehalten während sie `_save_goal_locked()` für jedes Goal aufrief, was zu Deadlock führte (bereits haltender Lock). Fix: Lock-Prüfung entfernt, da Methode nur noch innerhalb des bestehenden locks aufgerufen wird.
- 🐛 **Goal System — Optimistic lock check for None revision.** `expected_revision` konnte `None` sein wenn Goal frisch erstellt wurde und noch kein revision value geschrieben war. Fix: Fallback auf 0 in der Abfrage, damit der erste Schreibvorgang korrekt den initialen revision=0 erwartet.
- 🐛 **Goal System — /goal Command Intercept & Auto-Confirm Flow.** Der `/goal` Slash Command hat keine korrekte Interaktion im Chat gestartet (keine Bestätigungsabfrage). Fix: Command Handler erkennt jetzt das Goal-Kommando, erstellt ein temporäres Goal mit Status "pending_confirm" und sendet eine Bestätigungsnachricht an den User bevor der Task Loop startet.
- 🐛 **GoalLedger append() — Datei-Overwriting.** `append()` hat die Ledger-Datei im `'w'` (write) Mode geöffnet, wodurch alle bestehenden Einträge überschrieben wurden. Fix: Öffnung mit `'a'` (append) Mode, damit neue Events an bestehende Ledgers angehängt werden statt alles zu löschen.
- 🐛 **Goal System — Debug Logging entfernt.** Alle `debug:` prefixed commits (resume logging, old_status logging) wurden cleanup und nur die produktiven Ledger-Einträge behalten.

---
## [0.9.21.59] - 2026-11-26

### Fixed
- 🐛 **Signal — Queued Messages Antwort bei laufendem Task.** Wenn eine zweite Nachricht (z.B. "?") während eines laufenden Tasks ankommt, kehrte `process_pending_chat_inputs()` None zurück weil der parent assistant message noch nicht done war — kein `_stream_loop` startete und die Bridge schickte nie die Antwort zurück zu Signal. Fix: Async-Fallback-Poller (`_wait_and_stream`) der alle 200ms nach laufenden Tasks pollt, den Stream-Loop mit der gespeicherten `platform_msg_id` startet, und Duplikate verhindert (checkt ob Loop schon existiert).

## [0.9.21.58] - 2026-11-25

### Fixed
- 🐛 **Signal — Group Chat Messages wiederhergestellt.** Die Sendefunktion für Signal-Gruppen wurde repariert: Nach einem fehlerhaften Attempt zur "Optimierung" der Base64-Kodierung (der Gruppen-IDen im falschen Format `group.<single-base64>` erzeugt hat, was die API mit HTTP 400 "Invalid identifier" abgelehnt hat) wurde der korrekte Code mit doppelter Base64-Kodierung wiederhergestellt. Die Signal REST API erwartet `groupId` als `group.` + base64(base64(groupId)) — nur dieses Format wird akzeptiert.

---
## [0.9.21.57] - 2026-11-25

### Fixed
- 🔒 **Security — Dependency CVE Fixes.** Upgraded cryptography 47.0.0 → 50.0.2 (fixes OpenSSL vulnerability, Bleichenbacher timing oracle attack, DoS via X.509 certificate chain validation), PyJWT 2.13.0 → 2.15.1 (fixes RecursionError DoS in PyJWKClient and JWKS amplification vulnerability), certifi 2026.5.20 → 2026.11.20 via uv override (fixes compromised emSign root CA with leaked intermediate keys). CVEs: GHSA-39hc-v87j-747x, GHSA-3ww4-gg4f-jr7f, GHSA-537c-gmf6-5ccf, GHSA-2gx3-rcp4-g85q, GHSA-42vr-xj54-vc7v, GHSA-6q48-6c7w-9gw2.

## [0.9.21.56] - 2026-11-24

### Added
- 🧠 **Rolling Compaction — pi.dev style.** Prozentualer Trigger (configurable `% des contextWindow`, default 50%), verbatim Tail Keep (default 20k Tokens bleiben nach Compaction unverändert), Loop Guard verhindert Endlosschleifen von Summaries, Safety Timer resettet Guards bei fehlgeschlagener Summarization. Config: `CHAT_COMPACT_MODE=rolling`, `CHAT_COMPACT_PERCENT_THRESHOLD=50`, `CHAT_COMPACT_KEEP_RECENT_TOKENS=20000`. Admin UI: Mode-Toggle (classic ↔ rolling) im Chat Settings Panel.

### Fixed
- 🐛 **Compaction — Präzisere Token-Schätzung.** `estimate_tokens()` nutzt jetzt tiktoken für Texte >5 000 Zeichen (wo `len//4` bis zu 30% danebenliegt), und fällt auf `len//4` zurück wenn tiktoken nicht verfügbar ist. Performance: kurze Texte bleiben blitzschnell (~10% Fehler).
- 🐛 **Compaction — Schwellenwert gesenkt.** `CHAT_COMPACT_TOKEN_THRESHOLD` von 80k → 60k Tokens, damit früher getriggert wird und weniger Puffer zur Overflow-Grenze (125.440) bleibt. Verhindert "context size exceeded"-Errors bei langen Chats mit vielen Tool-Outputs.

---
- 🧠 **Rolling Compaction — pi.dev style.** Prozentualer Trigger (configurable `% des contextWindow`, default 50%), verbatim Tail Keep (default 20k Tokens bleiben nach Compaction unverändert), Loop Guard verhindert Endlosschleifen von Summaries, Safety Timer resettet Guards bei fehlgeschlagener Summarization. Config: `CHAT_COMPACT_MODE=rolling`, `CHAT_COMPACT_PERCENT_THRESHOLD=50`, `CHAT_COMPACT_KEEP_RECENT_TOKENS=20000`. Admin UI: Mode-Toggle (classic ↔ rolling) im Chat Settings Panel.

### Fixed
- 🐛 **Compaction — Präzisere Token-Schätzung.** `estimate_tokens()` nutzt jetzt tiktoken für Texte >5 000 Zeichen (wo `len//4` bis zu 30% danebenliegt), und fällt auf `len//4` zurück wenn tiktoken nicht verfügbar ist. Performance: kurze Texte bleiben blitzschnell (~10% Fehler).
- 🐛 **Compaction — Schwellenwert gesenkt.** `CHAT_COMPACT_TOKEN_THRESHOLD` von 80k → 60k Tokens, damit früher getriggert wird und weniger Puffer zur Overflow-Grenze (125.440) bleibt. Verhindert "context size exceeded"-Errors bei langen Chats mit vielen Tool-Outputs.

---

## [0.9.21.55] - 2026-11-24

### Fixed
- 🧹 **GoalPanel — Create Form und Repair Buttons entfernt.** Panel dient jetzt nur noch zur Anzeige (wie im pi plugin). Kein Input-Feld mehr zum Erstellen von Goals, keine "🔧 Repair Goal Files" Buttons. Neue Goals über `/goal` Slash Command erstellen.

---

## [0.9.21.54] - 2026-11-23

### Added
- 🎯 **Goal System — Full Frontend UI.** GoalPanel.svelte mit Ledger-Tabs, Budget-Ansicht, Recovery und Audit-Funktionen. Neue `stores/goal.ts` für State Management. Slash Command verfügbar in jedem Chat. All-goals View im Dashboard.

### Fixed
- 🐛 **Goal Router — FastAPI Route Ordering.** Alle SPEC-Routes vor CATCH-Wildcard verschoben (`{goal_id}`), um Router-Konflikte zu verhindern.
- 🐛 **Goal Router — Deprecated GET /audit/{goal_id} entfernt.** Verursachte Router-Conflict, jetzt durch spezifischere Endpoints ersetzt.
- 🐛 **Goal State Manager — Initialisierung.** `_prev_status` im `__init__` initialisiert, um undefined reference zu verhindern.

---

## [0.9.21.53] - 2026-11-23
### Fixed
- 🐛 **Signal — Edit Timeout & Antwort-Parsing.** `edit()` hat Response body (success/error JSON) nicht geparst; API-Fehler blieben unsichtbar. `int(message_id)` crasht bei leerer/ungültiger ID ohne Guard. HTTP timeout von 30→60s erhöht, da signal-cli-rest-api edits bis zu 45s braucht (variabel). Jetzt: response body parsing (List/Dict), message_id validation mit early return + warning, spezifischer `httpx.ReadTimeout` handler für Timeout-Fälle.

## [0.9.21.52] - 2026-11-23

### Fixed
- 🐛 **Signal — Send/Edit Fehlerbehandlung.** `send()`, `edit()` und `_send_with_attachment()` haben keinen HTTP status_code Check vor `resp.json()` gehabt. Bei HTTP 5xx/4xx von signal-cli REST API crashte der Call mit JSONDecodeError statt graceful zu loggen. Jetzt: try/except um alle POST-Calls, status_code Check auf (200, 201) bevor JSON geparsed wird, Warning-Logs bei Fehlern.

---

## [0.9.21.51] - 2026-11-20

### Fixed
- 🐛 **MCP Tool Server — BaseExceptionGroup Fehlerbehandlung.** McpError von MCP Clients (HTTP/stdio) löste intern `BaseExceptionGroup` aus anyio TaskGroups, der nicht von `except Exception:` gefangen wurde. Führt zu task cancellation ("Thinking..." ohne Antwort). Alle MCP-bezogenen exception handlers fangen jetzt `(Exception, BaseExceptionGroup)` — Fehler werden graceful ignoriert statt Tasks zu canceln. Betroffen: `_load_tool_servers()`, `invalidate_tool_server_cache()`, `_execute_external_tool()`, `get_tool_list()`.

---

## [0.9.21.50] - 2026-11-15

### Added
- 🧠 **TE Tool Pruning — evidenzbasierte Auto-Denylist.** Periodische Analyse (alle 20 Turns) erkennt ungenutzte Tools und generiert Empfehlungen ("immediate" / "recommended"). Recommendations werden automatisch in `tool_prune_decision` geschrieben; der Chat-Loop filtert die gedopten Tools aus der Tool-Liste. Konfigurierbar via `config.toml`: `[te_toolpruning] evidence_threshold = 5`, `check_interval = 20`.
- 🔧 **FastAPI Route-Auflösung für `/te/toolpruning/all` vor `{chat_id}`.** Verhindert falsches Routing von Tool-Namen als Chat-ID.

## [0.9.21.48] - 2026-11-15

### Added
- 📊 **Prompt Reading Progress — visuelle Progress-Bar während des Prefill (llama.cpp).** Ersetzt den "Working..."/Spinner durch eine animierten Fortschrittsbalken unter der Assistant-Antwort-Bubble. Transparentes Fallback für andere Provider (OpenAI etc.). Backend-parsing in `ai.py` war bereits implementiert; hinzugefügt: Event-Forwarding durch `chat_task.py`, Frontend-State in `stores/chat.ts`, Socket-Handling in `ChatPanel.svelte`, UI-Rendering in `AssistantMessage.svelte`.
- 🔧 **Generische provider_type-Erkennung.** Neue Helper-Funktion `_is_llama_like_provider()` ersetzt alle starren `provider_type == "llama.cpp"` Checks. Erkennt automatisch alle Provider mit `"llama*"` Prefix (z.B. `"llama.cpp"`, `"llama-swap"`, benutzerdefinierte Proxies). Backend (`ai.py`, `chat_task.py`), Admin-Router und Frontend-Modals sind angepasst. Keine Breaking Changes — bestehende `"llama.cpp"` Provider funktionieren unverändert.

## [0.9.21.49] - 2026-11-15

### Fixed
- 🐛 **Prompt Progress — provider_type Check für echte llama-basierte Provider.** Die generische `_is_llama_like_provider()` Erkennung wurde gefixt, damit prompt_progress events nur bei echten llama-basierten Providern (`llama.cpp`, `llama-swap`) gefeuert werden. Vorher fehlte ein expliziter provider_type Check, was zu falschen Events bei anderen Providern führen konnte.

## [0.9.21.47] - 2026-11-15

### Added
- 📊 **Prompt Reading Progress — visuelle Progress-Bar während des Prefill (llama.cpp).** Ersetzt den "Working..."/Spinner durch eine animierten Fortschrittsbalken unter der Assistant-Antwort-Bubble. Transparentes Fallback für andere Provider (OpenAI etc.). Backend-parsing in `ai.py` war bereits implementiert; hinzugefügt: Event-Forwarding durch `chat_task.py`, Frontend-State in `stores/chat.ts`, Socket-Handling in `ChatPanel.svelte`, UI-Rendering in `AssistantMessage.svelte`.

## [0.9.21.46] - 2026-11-15

### Fixed
- 🎤 **Voice Mode — TTS-Ausgabe wird beim Senden neuer Nachrichten nicht mehr unterbrochen.** `stopTtsPlayback()` und `resetTtsBuffer()` werden nur noch aufgerufen, wenn Voice Mode inaktiv ist. Im Voice Mode läuft die Sprachausgabe weiter, während die STT-Erkennung eine neue Nachricht sendet.

## [0.9.21.45] - 2026-11-14

### Fixed
- 🐛 **Steering Messages — bleiben im Hauptstrang und erscheinen sofort.** Steering messages erhalten keinen `parent_id` mehr, damit sie im Chat-Verlauf nicht als Child-Thread erscheinen. Frontend zeigt steering_queued und steering_injected Events sofort an statt erst nach Reload.

---

## [0.9.21.44] - 2026-11-14

### Fixed
- 🐛 **Steer Queue — server message_id speichern.** `message_id` vom Server wird jetzt korrekt in der Datenbank gespeichert, damit Steering Queue Items beim Löschen die richtige Referenz haben.
- 🎤 **STT — Voice Recognition nach leerer Transkription/Error neu starten.** Provider-basierte STT restartet die Recognition automatisch nach leeren Ergebnissen oder Fehlern, statt stehenzubleiben.
- 📋 **Plus Menu — Overlay schließt Menü nicht mehr beim Button-Klick.** Prevents the overlay from accidentally closing the PlusMenu when clicking inside it.

---

## [0.9.21.42] - 2026-11-13

### Fixed
- 🔧 **Automations — Strukturierte Error-Messages auf REST API.** Der Router umging die strukturierten Errors aus `tools.py`. Ersetzt durch konsistente, kontextreiche Fehler:
  - `create_automation` / `update_automation`: Invalid RRULE → HTTP 422 mit `{error:"invalid_rrule", detail:{rule,missing_required,valid_examples}, suggestion}` statt raw `HTTPException(400, str(e))`.
  - Alle Endpoints mit Automation-ID (`get`, `toggle`, `delete`, `run`, `webhook`, `runs`): HTTP 404 → strukturierte Error mit `{error:"Automation ... not found.", detail:{exists:false, active_count:N, recent_ids:[...]}, suggestion}` statt `{detail:"automation not found"}`.
- 🔧 **Automations — Helper-Funktionen.** Neue `_get_recent_automations(user_id)` und `_automation_not_found_error(automation_id, recent_ids, active_count)` für konsistente 404-Response-Generierung über alle Endpoints hinweg.

---

## [0.9.21.41] - 2026-11-13

### Changed
- 🔧 **`search_files` — Parameterumbenennung `regex` → `is_regex`.** Klarere Benennung für besseren Intent-Ausdruck: ``is_regex=true`` erzwingt Regex, ``is_regex=false`` erzwingt Literal (auch bei erkannten Patterns), kein Wert/None → Auto-Detect. Backwards compatible – der Parameter-Name im Tool-Schema wurde geändert, die Logik und Auto-Detection bleiben unverändert.

---

## [0.9.21.40] - 2026-11-13

### Changed
- 🔍 **`search_files` — Auto-Detect für Regex-Patterns.** Heuristische Erkennung von Regex-Symbolen (`.*`, `\w`, `[a-z]`, `^`, `$`, `|`) im Query. Expliziter Override: ``regex=true`` erzwingt Regex, ``regex=false`` erzwingt Literal (auch bei erkannten Patterns). Legacy-Parameter ``filenames_only``/``filepaths_only`` als LEGACY markiert. Pagination-Beschreibung vereinfacht (offset → head_limit Reihenfolge klarer).

---

## [0.9.21.38] - 2026-11-07

### Added
- ⚠️ **Pricing Warning für unbekannte Modelle.** Graceful error handling bei fehlenden MODEL_WEIGHTS-Einträgen im TE Status Endpoint. Frontend zeigt Warnung an (gelb, mit HTML-Sanitization), wenn Pricing nicht konfiguriert ist — Modellname wird aus Error-Message extrahiert.

---

## [0.9.21.37] - 2025-08-04

### Changed
- 🔧 **Version bump.** Bumped version to 0.9.21.37.

---

## [0.9.21.22] - 2026-11-02

### Fixed
- 🐛 **TokenEconomizer empty values fix.** `effective_tokens`, `total_tokens`, `cache_savings_pct` und `session_cost_usd` waren immer 0, weil (a) `record_tool_call()` keine DB-Werte schrieb — nur leere Rows erstellt; (b) der `/api/chats/te/status` Endpoint las nur aus der DB und ignorierte den In-Memory-Cache. Behoben durch: Synchronisieren der DB-te_status Row mit berechneten Werten bei jedem Tool-Call; Hinzufügen von `get_session_costs()` Fallback im Endpoint, damit gecachte Werte auffüllen, wenn DB noch 0 ist (behandelt Restart und Pre-Migration Chats). Auch `get_session_estimate()` Formula behoben — `effective_tokens` jetzt fresh input tokens (`input - cache_read`) statt weighted cost, `cache_savings_pct` zeigt korrekt % des input served from cache, `session_cost_usd` auf 2 Dezimalstellen gerundet.

---

## [0.9.21.10] - 2026-10-16

### Added
- 📁 **Directory Watcher.** Neues `watch_directory` Tool zur Überwachung von Verzeichnisänderungen. Unterstützt sowohl Notification Mode (Systemnachricht) als auch Trigger Mode (auto-trigger neuer Agent-Turn auf Pattern-Match). Zentrale inotify Event-Polling verhindert Race Conditions zwischen mehreren Watchern.

### Fixed
- 🔧 **inotify Support.** ctypes Fallback für `inotify_init`/`inotify_add_watch`/`inotify_rm_watch` hinzugefügt, wenn Python 3.13 `os.inotify_*` Bindings nicht verfügbar sind. Path Resolution verbessert (pathlib.Path.home statt os.path.expanduser). Chat ID, User ID und Workspace werden korrekt an `start_directory_watch` übergeben.

---

## [0.9.21.36] - 2026-11-07

### Added
- 📱 **Mobile release→queue toggle.** Umschaltknopf zum Wechseln zwischen Release und Queue auf mobilen Geräten.
- ⬆️⬇️ **Queue move up/down buttons.** Items in der Steering Queue können per Button nach oben/unten verschoben werden.
- 👆 **Touch-friendly delete.** Touch-freundliche Lösch-Buttons für mobile Geräte.

### Fixed
- 🎤 **Voice Mode Icon Logik.** Zeigt Plus-Icon im initialen Chat an (wenn Voice nicht aktiv), Mikrofon nur wenn Voice aktiv. Verhindert falsches Mikrofon-Icon beim Öffnen eines neuen Chats.
- 🎤 **Voice Mode Transkription Race Condition.** Startet Audio-Capture (`getUserMedia` + `MediaRecorder`) VOR `SpeechRecognition.start()`. Zuvor war das Recognition-Objekt stumm, weil `getUserMedia` erst nach `recognition.start()` aufgerufen wurde — der Browser hat den Mic-Zugriff blockiert und keine Transkription kam an.

---

## [0.9.21.35] - 2026-11-05

### Added
- 🔍 **`search_files` — erweiterte Parameter.** Neue `mode`-Parameter für Ausgabeformat (`content`, `files_with_matches`, `count`). Kontextzeilen vor/nach Matches mit `context_before`/`context_after` (intern ripgrep `-C`). Pagination über `head_limit` und `offset`. Einzelne Dateipfade als Suchziel unterstützt (nicht nur Verzeichnisse).

### Changed
- 🔧 **`search_files` — Legacy-Flags.** `filenames_only` und `filepaths_only` sind jetzt veraltet; `mode` wird bevorzugt.

---

## [0.9.21.34] - 2026-11-03

### Added
- 🎯 **Steering Queue mit Short/Long Press.** Kurzer Klick auf den Button steuert sofort (sofortiges Senden), langer Druck queue'd die Nachricht für die Bearbeitung nach Abschluss. `UnifiedButton` unterstützt jetzt beide Modi mit visuellem Feedback.
- ⌨️ **Ctrl+Enter queue't statt zu steeren.** Strg+Eingabe fügt Nachrichten in die Steering Queue ein, statt sie sofort zu senden.
- 📋 **Combined Steering Queue UI.** Steering und Combined Queue sind in einer einzigen, farbcodierten Liste zusammengefasst (`SteerQueueList.svelte`). Steer-Nachrichten (grün) und Combined-Nachrichten (amber) werden visuell unterschieden.
- 💬 **Steering messages im Chat-Verlauf.** Injizierte Steering-Nachrichten werden im Chat als inline-Zwischennachrichten angezeigt, mit demselben Stil wie normale Steer-Messages.
- 🔄 **Wake-up mechanism für Steering Queue.** Task Loop pollt aktiv auf neue Steering Queue Items und weckt den Loop bei neuen Einträgen auf — keine Messages mehr verloren.

### Fixed
- 🐛 **Input clearing bei queue operations.** Input wird jetzt synchron via `clearInput()` export cleared, nicht asynchron — verhindert Race Conditions beim Senden/Queue'n.
- 🐛 **Race condition im chat sending flow.** `sending` guard wird sofort nach der Prüfung gesetzt (nicht erst nach API-Aufruf), verhindert duplicate steer-queue calls und lost messages.
- 🐛 **Duplicate code entfernt.** Doppelte `toggle` functions, `button` tags, closing braces und return statements in `ChatPanel.svelte`, `UnifiedButton.svelte` und `handleClick` bereinigt.
- 🐛 **Steering message management.** Steering messages werden korrekt aus der regular `queuedMessages` Filter ausgeschlossen, duplicate additions entfernt, und bei `chat:steering_injected` aus der Queue gelöscht.
- 🐛 **Missing imports behoben.** `emit_to_user` in `steer_task`, `steer_queue` und `steer_task` importiert — verhindert 500 errors. Circular import in `opencode.py` aufgelöst.
- 🐛 **Svelte 5 reactivity fixes.** `$derived.by` statt `$derived` für komplexe derived logic, optional chaining auf `$steeringQueues` entfernt, `onsteerqueue`/`onsteerqueuedelete` korrekt in `$props()` destructuriert.
- 🐛 **Browser-compatible UUID generation.** `crypto.randomUUID()` durch browser-kompatibles ID-Generator ersetzt.
- 🐛 **Enter key behavior.** Sendet normal wenn nicht gestreamt, steert nur während Streaming — verhindert versehentliches Steeren bei normalem Chat.
- 🐛 **Shiki highlighter singleton.** Shiki Highlighter wird als Singleton geteilt, verhindert multiple Instanzen und Memory-Leaks.
- 🐛 **Error handling.** `loadChat` catch block hinzugefügt für unhandled 'chat not found' errors. Missing catch clauses in `handleSteer` und `handleSteerQueue` wiederhergestellt.
- 🐛 **Dead code cleanup.** Unused `chat_id` parameter aus runner functions entfernt, dead steering check in `opencode` bereinigt.
- 🐛 **Toast notifications entfernt.** Unnötige Toasts bei queue operationen entfernt für saubereres UX.

### Changed
- 🔧 **Steering message prefix entfernt.** `[STEERING]` Prefix aus injizierten Messages gelöscht — steering messages werden jetzt als normale inline messages gerendert, nicht mehr mit Prefix.


### Fixed
- 🐛 **TE Status Panel "No tool calls in this session."** Der Fallback im TE-Status-Endpoint (`routers/te.py`) hat Tool-Calls in `ChatMessage.usage` gesucht, aber das `usage`-JSON enthält nur Token-Metriken. Tool-Calls stehen in der `output`-Spalte als `function_call` Items im JSON-Array. Der Fallback liest jetzt Tool-Calls korrekt aus `ChatMessage.output` und extrahiert `name` aus `function_call`-Items (sowohl old-format `{type: "function_call", name: "..."}` als auch Responses API format `{role: "assistant", content: [{type: "tool_use", name: "..."}]}`).

## [0.9.21.32] - 2026-11-03

### Added
- 🚀 **Lazy Loading für Chat Messages.** Paginierter Message-Endpoint (`GET /api/chats/{chat_id}/messages?limit=50&offset=0`) und `ChatMessage.get_by_chat_paginated()` Methode. Frontend lädt nur erste 50 Messages initial, Rest wird lazy beim Scrollen nachgeladen. Initiale Ladezeit von ~5s auf <1s für lange Chats.
- ⬅️➡️ **Tab-Navigation Pfeiltasten.** Vorheriger/Nächster Tab Buttons in der Tab-Leiste (links neben Split-Button). Zyklisches Navigieren durch alle offenen Tabs. Vollständig i18n-supportiert (DE, EN, ES, FR, JA, KO, PT-BR, RU, ZH-CN, ZH-TW).
- 🖱️ **Middle-Click zum Schließen von Tabs.** Mittlere Maustaste auf Tab schließt diesen sofort (wie in Browser-Tabs). Gleicher Handler wie Rechtsklick → "Close Tab".
## [0.9.21.31] - 2026-11-02

### Fixed
- 🔧 **TEConfigPanel "No TokenEconomizer data available" Bug.** `{#else if configData || true}` Bedingung zeigte Config-Bereich IMMER an, auch wenn `configData` null war — dadurch wurde Empty State Meldung (`!loading && !error`) parallel zur Config angezeigt. Jetzt: `{#else if configData}` (ohne `|| true`) und Empty State nur bei `!loading && !error && !configData`. Config-UI zeigt korrekte Toggles mit Default-Werten an, auch wenn keine TE Config in config.toml existiert.
## [0.9.21.30] - 2026-11-02

### Fixed
- 🐛 **TokenEconomizer Micro Skills fehlgeschlagen wegen `nest_asyncio` ImportError.** `get_injected_facts()` und `persist_facts_from_tracker()` in `repo_facts.py` importierten `nest_asyncio`, das nicht im venv installiert war. Jetzt: `nest_asyncio` nachinstalliert (`pip3 install nest_asyncio`), Micro Skills funktionieren wieder — rule-based error pattern learning (≥3 repeats) und system-prompt injection aktiv.
- 🔧 **TeStatusPanel Svelte 5 Migration abgeschlossen.** Alle `$state` primitive values verwenden jetzt direkte Assignment (`=`) statt `.set()`, duplicate `getTeStatus()` calls entfernt, `$effect(() => { ... })` Block geschlossen. Frontend zeigt korrekte Token-Statistiken: `effective_tokens`, `total_tokens`, `cache_savings_pct`, `session_cost_usd`.
## [0.9.21.29] - 2026-11-02

### Fixed
- 🐛 **OpenAI Chat Completions Usage-Events enthielten keine Cache-Daten.** `stream_openai_completions()` extrahierte nur `prompt_tokens`, `completion_tokens`, `total_tokens` aus dem Usage-Chunk und warf `cache_read_input_tokens` + `prompt_token_details` weg. Jetzt: beide Felder werden mitgegeben, sodass `effective_tokens` korrekt `input - cache_read` berechnet.

## [0.9.21.28] - 2026-11-02

### Fixed
- 🐛 **TokenEconomizer `effective_tokens` zeigte weighted cost statt fresh input.** `/api/chats/te/status` Endpoint ignorierte die `TeStatus` DB row komplett und berechnete alles neu aus Messages. Jetzt: DB-Primary (liest `te_status` direkt), Message-Fallback (berechnet live wenn keine row existiert). `effective_tokens` = `sum(input - cache_read)` pro Turn — zeigt echte uncached prompt size. `session_cost_usd` bleibt weighted für billing-Genauigkeit. Backfix: `backfill_te.py` berechnet jetzt auch fresh input tokens statt weighted cost.

## [0.9.21.27] - 2026-11-02

### Fixed
- 🐛 **TokenEconomizer `record_tool_call()` never wrote to DB.** `get_session_factory()` returned an async_sessionmaker, not a session — calling `.execute()` on it raised AttributeError silently, so tool_usage and te_status stayed empty. Rewrote all DB access to use `async with get_session_factory()() as session:` (correct async context manager pattern). Also fixed `TeStatus.get_by_chat()` and `TeStatus.ensure()` in models/te.py and `get_session_costs()` in cost_tracker.py to use the same pattern.

## [0.9.21.26] - 2026-11-02

### Fixed
- 🐛 **TokenEconomizer empty values when no te_status row exists.** The `/api/chats/te/status` endpoint returned hardcoded zeros when no `TeStatus` DB row existed (which is the case before any tool call has been recorded). Now falls back to in-memory cache via `get_session_costs()` even when no DB row exists, so cached token data from previous sessions is displayed.

## [0.9.21.25] - 2026-11-01

### Fixed
- 🐛 **TokenEconomizer frontend display.** Frontend bundle was not rebuilt after TE feature addition — `TeStatusPanel.svelte` and related UI code were missing from the production JS chunks. Rebuilt frontend and deployed to main so `/te-status` panel renders correctly in the UI.

## [0.9.21.24] - 2026-11-01

### Fixed
- 🐛 **TokenEconomizer `TeStatus.get_by_chat()` query.** Method was a `@staticmethod` referencing undefined `cls`, and used `session.get(cls, chat_id)` which does a PK lookup instead of filtering by the `chat_id` FK. Changed to `@classmethod` with proper `sa_select(cls).where(cls.chat_id == chat_id)` query — now returns the correct row so TE status data is persisted and readable.

## [0.9.21.23] - 2026-11-01

### Fixed
- 🐛 **TokenEconomizer cache data extraction.** `get_session_estimate()` and `calculate_cost()` were reading `cache_read_input_tokens` / `cache_creation_input_tokens` fields that don't exist in cptr's usage records. Data is stored as `input_tokens_details.cached_tokens`. Added `_extract_cache_tokens()` helper that handles both the standard field names and cptr's nested layout, so cache-aware token accounting now works correctly with real data. Also increased `session_cost_usd` rounding precision from 2 to 8 decimal places (values under $0.01 were being rounded to 0).

## [0.9.21.21] - 2026-11-01

### Fixed
- 🐛 **TokenEconomizer empty values fix.** `effective_tokens`, `total_tokens`, `cache_savings_pct`, `pricing_overhead` and `session_cost_usd` were always 0 because (a) `record_tool_call()` never wrote DB values — only created empty rows; (b) the `/api/chats/te/status` endpoint read only from DB, ignoring the in-memory cache where actual data lived. Fixed by: syncing DB `te_status` row with computed values on every tool call; adding `get_session_costs()` fallback in the endpoint so cached values fill in when DB is still 0 (handles restarts and pre-migration chats). Also fixed `get_session_estimate()` formula — `effective_tokens` is now fresh input tokens (`input - cache_read`) instead of weighted cost, `cache_savings_pct` correctly shows % of input served from cache, `session_cost_usd` rounded to 2 decimal places.

### Added
- 🔍 **`search_files` — `filepaths_only` parameter.** Returns relative file paths (e.g. `cptr/utils/ai.py`) instead of matching lines, for use-cases that only need file discovery.
- 💰 **TE Pricing admin settings.** Full CRUD for custom model pricing (`/api/admin/te/pricing`) with a new Settings tab, grouped by provider, showing defaults, overrides, and merged values. Add/delete custom models supported.

### Fixed
- 🐛 **Admin pricing UI fixes.** Null-checked `groupByProvider` to prevent `'can't convert undefined to object'`, moved Svelte template reduce logic out of the template, removed duplicate TE Pricing routes from `admin.py`, removed redundant data transform (backend already returns `{defaults, custom, merged}`), adapted `getTePricing` to actual `{models, overrides}` API response format, switched pricing tab to 'dollar' icon (Iconoir SVG).
- 🐛 **`search_files` — `filepaths_only` path extraction.** Corrected path extraction logic for relative paths so deduplicated file paths are properly returned.
- 🐛 **TE UI fixes.** Removed `hasChatContent` guard that disabled TE UI buttons, added header button and plus menu entry, fixed missing `commandTeConfig` key, improved padding/spacing, added missing `teConfig` translations to all locales, fixed HTML escaping in TE status messages, fixed Svelte `$props()` destructuring for `onteStatus`.
- 🐛 **Frontend:** Load fonts locally instead of from Google Fonts.

### Docs
- 📝 **Clarify `filenames_only` vs `filepaths_only`.** Updated docstrings to clearly distinguish bare filenames (`ai.py`) from relative file paths (`cptr/utils/ai.py`).

## [0.9.21.20] - 2026-11-01

### Fixed
- 🐛 **TokenEconomizer test fixes.** Fixed `command_not_found` regex (end-of-string anchor + optional group), fixed `module_not_found` regex (`can't` vs `cannot`). Made `record_fact_fire()` async for proper await in tests. Fixed mock commit as async in `test_updates_fire_status`. Fixed `test_loop_guard.py` config_overrides nesting + envelope param. Fixed `test_pricing_wrapper.py` floating-point tolerance + total_tokens. Fixed `test_cost_tracker.py` async mock patterns. Fixed `test_tool_usage_tracker.py` async context manager mocks. Added `pytest.ini` with `asyncio_mode=auto`. All 108 tests now passing.
- 🐛 **Fix `get_active_facts()` await in chat_task.py.** The function is async but was called sync at 3 call sites (lines 1958, 2324, 2641), causing `TypeError: 'coroutine' object is not iterable`. Now properly awaited at all locations.

## [0.9.21.18] - 2026-10-31

### Added
- 🧪 **TokenEconomizer integration (Phase 0).** Copied TE reference implementation to `cptr/utils/te/` (pricing, config, loopguard, microskills, toolprune, trace modules). Added SQLAlchemy models (`TeStatus`, `ToolUsage`, `RepoFacts`, `LoopEnvelope`) and Alembic migration for new DB tables.
- 🧪 **TokenEconomizer integration (Phase 3).** Frontend TE Skills Panel — Svelte component in Burger menu displaying learned repository facts with fire status (🗝️/💡) and confirmation counts. Slash command `/te-skills` opens the panel. Fixed missing `onteSkills` prop chain (`ChatInput` → `ChatPanel`).

## [0.9.21.19] - 2026-11-01

### Added
- 🧪 **TokenEconomizer integration (Phase 1).** Pricing/Cost Monitoring — `pricing_wrapper.py` mit absoluten Dollar-Preisen pro Model, `cost_tracker.py` für Session-Tracking in SQLite, `/api/chats/te/status` Endpoint, Frontend TE Status Panel im Burger Menü. Slash command `/te-status` öffnet Panel.
- 🧪 **TokenEconomizer integration (Phase 2).** Tool Pruning Vorschläge — Hybrid-Ansatz: `analyze_tool_pruning()` erkennt nie genutzte oder über X Sessions ungenutzte Tools, `/api/chats/te/toolpruning/apply/{chat_id}` Endpoint, Frontend TE Tools Panel mit Apply-Buttons. Slash command `/te-tools` öffnet Panel.
- 🧪 **TokenEconomizer integration (Phase 4).** Loop Guard — Turn-level failure-loop intervention: `loop_guard.py` mit DB-persistiertem State, 2-Tier-Cascade (Tier-0 rule-based + optional Tier-1 LLM Judge), Nudge als Toast-Nachricht, Abort-Vorschlag als Banner mit manueller Bestätigung (kein Auto-Stop!). Svelte Components `LoopNudgeToast.svelte` und `LoopAbortBanner.svelte` in `ChatPanel.svelte` integriert. Socket.IO Events (`loop_nudge`, `loop_abort_request`, `loop_guard_status`) broadcasten via `socket/main.py`.
- 🧪 **TokenEconomizer integration (Phase 5).** Config Management — `/api/chats/te/config` + `/api/chats/te/config/update` Endpoints zum Lesen/Schreiben von TE Config in config.toml. Frontend TE Config Panel (`TEConfigPanel.svelte`) mit Core Toggles (microskills, toolpruning, loopguard) und Advanced Expandable Section (max_facts, max_tokens, thresholds). Admin Settings Integration: `/api/admin/te/pricing` CRUD endpoints zum Verwalten von Model-Preisen.

## [0.9.21.17] - 2026-10-27

### Fixed
- 🐛 **Workspace data corruption prevention.** Added `_safe_workspace_data()` to sanitize workspace data on write. Prevents corruption where `workspace.data` becomes an integer (0) or malformed string by ensuring only valid dicts are stored. Handles existing corruption by parsing JSON strings or defaulting to `{}`.
## [0.9.21.16] - 2026-10-27

### Fixed
- 🐛 **Workspace data deserialization.** Fixed `ValueError` caused by corrupted `workspace.data` values (integers or malformed JSON strings). The `get_workspace` endpoint now safely handles string/integer data types via explicit JSON parsing with fallback to `{}`.
## [0.9.21.15] - 2026-10-24

### Fixed
- 🎨 **Send button styling.** Darker blue gradient (blue-600 → indigo-800) for FAB and chat send buttons. Fixed chat button to use fixed `h-12 w-12` size so it doesn't change between states. Reduced send arrow icon to 20px for better visual balance.

## [0.9.21.14] - 2026-10-20

### Fixed
- 🐛 **Telegram image forwarding.** Bridge `_send_final_files` is now always called after the final text edit, ensuring generated images and displayed files are sent to Telegram chats. Previously, short responses caused an early return before files were forwarded.

## [0.9.21.13] - 2026-10-20

### Added
- 📎 **Telegram file forwarding.** Bridge `_send_final_files` scans task output items for file entries (images, documents) and sends them as Telegram photos/documents via `send_photo`/`send_document`. Deduplicates by path.
- 🖼️ **Telegram image & document forwarding.** Images generated via `image_generate` are now sent to Telegram chats as photos. Files displayed via `display_file` (images, PDFs, documents) are forwarded as photos or documents. Artifacts from `create_artifact` are sent as documents. MIME types are correctly detected from file extensions.

## [0.9.21.12] - 2026-10-20

### Added
- 📎 **Telegram file forwarding.** Bridge `_send_final_files` scans task output items for file entries (images, documents) and sends them as Telegram photos/documents via `send_photo`/`send_document`. Deduplicates by path.

## [0.9.21.11] - 2026-10-17

### Changed
- 🔖 **Version bump.** Bumped version to 0.9.21.11.

## [0.9.21.9] - 2026-10-16

### Added
- ⏱️ **get_current_time.** Enhanced to return rich temporal context in structured JSON format.
- 📁 **Directory Watcher.** New `watch_directory` tool to monitor directories for file changes. Supports both Notification Mode (system message) and Trigger Mode (auto-trigger new agent turn on pattern match).

### Fixed
- 🔧 **inotify support.** Added ctypes fallback for `inotify_init`/`inotify_add_watch`/`inotify_rm_watch` when Python 3.13 lacks `os.inotify_*` bindings.
- 🐛 **Race condition.** Centralized inotify event polling in the manager to prevent multiple watchers from competing for the same global fd.

## [0.9.21.7] - 2026-10-16

### Fixed
- 📱 **Mobile UX.** Resolved FAB race conditions and build errors.
- 🛠️ **Alembic Migrations.** Fixed workspace ID autoincrement issues.

### Docs
- 📝 **Mobile UX Plan.** Updated documentation and feature wishes.

## [0.9.21.6] - 2026-10-10

### Fixed
- 📱 **Mobile FAB.** Fixed the race condition where the menu was invisible and the overlay blocked interaction.

## [0.9.21.5] - 2026-10-10

### Improved
- 📱 **Mobile UX.** Expanded the touch target for the `MobileFab` component using an invisible hitbox, ensuring better responsiveness on mobile devices.

## [0.9.21.3] - 2026-10-10

### Fixed
- 🛠️ **Alembic Migrations.** Fixed a malformed migration script (`0005_fix_workspaces_autoincrement.py`) that caused application startup failures.

## [0.9.21.1] - 2026-10-09

### Added
- 📊 **Llama Metrics.** Live token rates and detailed generation statistics (prompt, reasoning, response, etc.) during requests.
- 📁 **Enhanced File Browser.** Improved UI with customizable columns (size, modified, created) and "touch" functionality for modification dates.

## [0.9.21] - 2026-08-04

### Added
- 📊 **Usage has its own Settings page.** See your token activity, active streaks, favorite models, busy days, and most used tools in one place.
- 🛠️ **Tool approval has its own Admin page.** Admins can choose the review model and decide which built-in tools can run automatically.

### Changed
- 🤖 **Agent chats can start from Home.** Coding agents can now answer even when a chat is not attached to a workspace.
- 🌐 **Browser sessions recover more smoothly.** Browser streaming catches up faster when video falls behind and cleans up more reliably when a session closes.
- 🧰 **OpenCode on Docker is easier to connect.** Computer now tries the right host address when needed and gives clearer setup guidance if it cannot connect.
- 📝 **More C and C++ files open with the right language.** Files ending in `.cc`, `.cxx`, `.hh`, and `.hxx` are now recognized.

### Fixed
- 💬 **Empty replies are retried instead of getting stuck.** If a chat service sends back nothing useful, Computer now tries again before showing a failure.
- 🔊 **Text-to-speech cleans up after playback.** Listening to a message no longer leaves old audio resources around.
- 🧰 **Deleted agent profiles stay deleted right away.** Removing a saved agent now saves the change immediately.
- 💻 **Terminal and browser sessions close more cleanly.** Leaving a session is less likely to leave old listeners or other connections behind.
- 📱 **Signal message edits work more naturally.** Updated replies are now sent as edits when Signal supports it.

## [0.9.20] - 2026-08-01

### Added
- 🔍 **Enhanced File Search.** Improved `search_files` with path, context-lines, and paging modes.
- 📜 **Terminal Scrollback.** Configurable terminal session history via `terminal.scrollback_kb`.
- 📅 **Workspace Schedules UI.** Visual interface for managing workspace-scoped schedules in the sidebar.
- 👁️ **Workspace Watch.** Real-time filesystem monitoring via `inotify` for workspace changes.

### Changed
- 🤖 **Agent chats can start from Home.** Coding agents can now answer even when a chat is not attached to a workspace.
- 🌐 **Browser sessions recover more smoothly.** Browser streaming catches up faster when video falls behind and cleans up more reliably when a session closes.
- 🧰 **OpenCode on Docker is easier to connect.** Computer now tries the right host address when needed and gives clearer setup guidance if it cannot connect.
- 📝 **More C and C++ files open with the right language.** Files ending in `.cc`, `.cxx`, `.hh`, and `.hxx` are now recognized.

### Fixed
- 💬 **Empty replies are retried instead of getting stuck.** If a chat service sends back nothing useful, Computer now tries again before showing a failure.
- 🔊 **Text-to-speech cleans up after playback.** Listening to a message no longer leaves old audio resources around.
- 🧰 **Deleted agent profiles stay deleted right away.** Removing a saved agent now saves the change immediately.
- 💻 **Terminal and browser sessions close more cleanly.** Leaving a session is less likely to leave old listeners or other connections behind.
- 📱 **Signal message edits work more naturally.** Updated replies are now sent as edits when Signal supports it.

## [0.9.19] - 2026-07-31

### Changed
- 🗂️ **Chat branching from Open WebUI.** Regenerating or editing a message in Open WebUI now creates proper branches in the cptr sidebar, just like it does in OWUI. Requires custom headers on the OWUI connection (copy from Gateway settings).
- 📡 **More header templates.** Gateway settings now shows the full recommended header config for Open WebUI connections, including message and task type forwarding. One-click copy. Requires Open WebUI ≥ 0.9.7.

### Fixed
- 🐛 **Chat metadata could be empty on second turn.** Fixed an operator precedence issue in message resolution.

## [0.9.18] - 2026-07-31

### Added
- 📊 **Usage Dashboard.** View token usage and active streaks in a new Usage tab in settings.

## [0.9.17] - 2026-07-31

### Added
- 🚀 **Automatic Deployment.** The system now handles deployments to the main branch automatically after feature verification.

## [0.9.16] - 2026-07-31

### Added
- 🛠️ **Tool-calling logs.** View detailed logs of all tool calls and their responses in a new Logs tab in Admin settings.

## [0.9.15] - 2026-07-31

### Added
- 🤖 **Sub-agent support.** The AI can now spawn sub-agents to handle specialized tasks in parallel.

## [0.9.14] - 2026-07-31

### Added
- 🖼️ **Image generation.** Ask the AI to create images directly in the chat.

## [0.9.13] - 2026-07-31

### Added
- 🎙️ **Voice mode.** Talk to the AI using your microphone.

## [0.9.12] - 2026-07-31

### Added
- 📱 **PWA support.** Install Computer as a standalone app on your device.

## [0.9.11] - 2026-07-31

### Added
- 🌐 **Browser access.** Let the AI browse the web to find information.

## [0.9.10] - 2026-07-31

### Added
- 🤖 **Codex agent.** Connect Codex as an AI backend. Configure the command path and model list from the new Agents tab in admin settings.

## [0.9.9] - 2026-07-31

### Added
- 🧠 **Memory.** The AI can now remember things about you and your projects. Memories are stored per user and per workspace, and are automatically included in future conversations. You can view, edit, and delete memories from the new Memory tab in Settings. Admins can also turn on background memory review, which lets the AI quietly pick up on preferences and patterns as you chat.

## [0.9.8] - 2026-07-31

### Added
- 🖼️ **Image understanding.** The AI can now read and describe images from your workspace. Open a screenshot or image file and it just works, across all providers.
- 🎨 **Image generation and editing.** Ask the AI to create or edit images right from the chat. Generated images are saved to your workspace and displayed inline in the conversation. Supports any OpenAI-compatible image API. Configure from the new Images tab in admin settings.

## [0.9.7] - 2026-07-31

### Added
- 🧠 **Reasoning display.** Models that think before responding (like o3 or Claude with extended thinking) now show their reasoning in the chat. Thought steps appear as collapsible sections you can expand to see what the AI was considering.

## [0.9.6] - 2026-07-31

### Added
- 🕵️ **SearXNG web search.** Choose SearXNG in Web settings and connect Computer to your own search instance.

## [0.9.5] - 2026-07-31

### Added
- 🔍 **Better chat search.** Searching your chats now looks at chat IDs, titles, summaries, and message content all at once, with smarter ranking. Exact and prefix matches on titles and IDs show up first, then summary matches, then message content. You can also filter by workspace and choose whether to include sub-agent chats.

## [0.9.4] - 2026-07-31

### Added
- 🎙️ **Voice dictation in the terminal.** The mobile shortcut bar now has a microphone button that lets you dictate text directly into the terminal using speech recognition. Speak your message, and cptr will transcribe it, send it to the AI, and read the response back to you out loud. The mic re-arms automatically so you can have a back-and-forth conversation without touching the screen.

## [0.9.3] - 2026-07-31

### Added
- 📊 **Usage Dashboard.** View token usage and active streaks in a new Usage tab in settings.

## [0.9.2] - 2026-07-31

### Added
- 🚀 **Automatic Deployment.** The system now handles deployments to the main branch automatically after feature verification.

## [0.9.1] - 2026-07-31

### Added
- 🛠️ **Tool-calling logs.** View detailed logs of all tool calls and their responses in a new Logs tab in Admin settings.

## [0.9.0] - 2026-07-31

### Added
- 🤖 **Sub-agent support.** The AI can now spawn sub-agents to handle specialized tasks in parallel.

## [0.8.9] - 2026-07-31

### Added
- 🖼️ **Image generation.** Ask the AI to create images directly in the chat.

## [0.8.8] - 2026-07-31

### Added
- 🎙️ **Voice mode.** Talk to the AI using your microphone.

## [0.8.7] - 2026-07-31

### Added
- 📱 **PWA support.** Install Computer as a standalone app on your device.

## [0.8.6] - 2026-07-31

### Added
- 🌐 **Browser access.** Let the AI browse the web to find information.

## [0.8.5] - 2026-07-31

### Added
- 🤖 **Codex agent.** Connect Codex as an AI backend. Configure the command path and model list from the new Agents tab in admin settings.

## [0.8.4] - 2026-07-31

### Added
- 🧠 **Memory.** The AI can now remember things about you and your projects. Memories are stored per user and per workspace, and are automatically included in future conversations. You can view, edit, and delete memories from the new Memory tab in Settings. Admins can also turn on background memory review, which lets the AI quietly pick up on preferences and patterns as you chat.

## [0.8.3] - 2026-07-31

### Added
- 🖼️ **Image understanding.** The AI can now read and describe images from your workspace. Open a screenshot or image file and it just works, across all providers.
- 🎨 **Image generation and editing.** Ask the AI to create or edit images right from the chat. Generated images are saved to your workspace and displayed inline in the conversation. Supports any OpenAI-compatible image API. Configure from the new Images tab in admin settings.

## [0.8.2] - 2026-07-31

### Added
- 🧠 **Reasoning display.** Models that think before responding (like o3 or Claude with extended thinking) now show their reasoning in the chat. Thought steps appear as collapsible sections you can expand to see what the AI was considering.

## [0.8.1] - 2026-07-31

### Added
- 🕵️ **SearXNG web search.** Choose SearXNG in Web settings and connect Computer to your own search instance.

## [0.8.0] - 2026-07-31

### Added
- 🔍 **Better chat search.** Searching your chats now looks at chat IDs, titles, summaries, and message content all at once, with smarter ranking. Exact and prefix matches on titles and IDs show up first, then summary matches, then message content. You can also filter by workspace and choose whether to include sub-agent chats.

## [0.7.9] - 2026-07-31

### Added
- 🎙️ **Voice dictation in the terminal.** The mobile shortcut bar now has a microphone button that lets you dictate text directly into the terminal using speech recognition. Speak your message, and cptr will transcribe it, send it to the AI, and read the response back to you out loud. The mic re-arms automatically so you can have a back-and-forth conversation without touching the screen.

## [0.7.8] - 2026-07-31

### Added
- 📊 **Usage Dashboard.** View token usage and active streaks in a new Usage tab in settings.

## [0.7.7] - 2026-07-31

### Added
- 🚀 **Automatic Deployment.** The system now handles deployments to the main branch automatically after feature verification.

## [0.7.6] - 2026-07-31

### Added
- 🛠️ **Tool-calling logs.** View detailed logs of all tool calls and their responses in a new Logs tab in Admin settings.

## [0.7.5] - 2026-07-31

### Added
- 🤖 **Sub-agent support.** The AI can now spawn sub-agents to handle specialized tasks in parallel.

## [0.7.4] - 2026-07-31

### Added
- 🖼️ **Image generation.** Ask the AI to create images directly in the chat.

## [0.7.3] - 2026-07-31

### Added
- 🎙️ **Voice mode.** Talk to the AI using your microphone.

## [0.7.2] - 2026-07-31

### Added
- 📱 **PWA support.** Install Computer as a standalone app on your device.

## [0.7.1] - 2026-07-31

### Added
- 🌐 **Browser access.** Let the AI browse the web to find information.

## [0.7.0] - 2026-07-31

### Added
- 🤖 **Codex agent.** Connect Codex as an AI backend. Configure the command path and model list from the new Agents tab in admin settings.

## [0.6.9] - 2026-07-31

### Added
- 🧠 **Memory.** The AI can now remember things about you and your projects. Memories are stored per user and per workspace, and are automatically included in future conversations. You can view, edit, and delete memories from the new Memory tab in Settings. Admins can also turn on background memory review, which lets the AI quietly pick up on preferences and patterns as you chat.

## [0.6.8] - 2026-07-31

### Added
- 🖼️ **Image understanding.** The AI can now read and describe images from your workspace. Open a screenshot or image file and it just works, across all providers.
- 🎨 **Image generation and editing.** Ask the AI to create or edit images right from the chat. Generated images are saved to your workspace and displayed inline in the conversation. Supports any OpenAI-compatible image API. Configure from the new Images tab in admin settings.

## [0.6.7] - 2026-07-31

### Added
- 🧠 **Reasoning display.** Models that think before responding (like o3 or Claude with extended thinking) now show their reasoning in the chat. Thought steps appear as collapsible sections you can expand to see what the AI was considering.

## [0.6.6] - 2026-07-31

### Added
- 🕵️ **SearXNG web search.** Choose SearXNG in Web settings and connect Computer to your own search instance.

## [0.6.5] - 2026-07-31

### Added
- 🔍 **Better chat search.** Searching your chats now looks at chat IDs, titles, summaries, and message content all at once, with smarter ranking. Exact and prefix matches on titles and IDs show up first, then summary matches, then message content. You can also filter by workspace and choose whether to include sub-agent chats.

## [0.6.4] - 2026-07-31

### Added
- 🎙️ **Voice dictation in the terminal.** The mobile shortcut bar now has a microphone button that lets you dictate text directly into the terminal using speech recognition. Speak your message, and cptr will transcribe it, send it to the AI, and read the response back to you out loud. The mic re-arms automatically so you can have a back-and-forth conversation without touching the screen.

## [0.6.3] - 2026-07-31

### Added
- 📊 **Usage Dashboard.** View token usage and active streaks in a new Usage tab in settings.

## [0.6.2] - 2026-07-31

### Added
- 🚀 **Automatic Deployment.** The system now handles deployments to the main branch automatically after feature verification.

## [0.6.1] - 2026-07-31

### Added
- 🛠️ **Tool-calling logs.** View detailed logs of all tool calls and their responses in a new Logs tab in Admin settings.

## [0.6.0] - 2026-07-31

### Added
- 🤖 **Sub-agent support.** The AI can now spawn sub-agents to handle specialized tasks in parallel.

## [0.5.9] - 2026-07-31

### Added
- 🖼️ **Image generation.** Ask the AI to create images directly in the chat.

## [0.5.8] - 2026-07-31

### Added
- 🎙️ **Voice mode.** Talk to the AI using your microphone.

## [0.5.7] - 2026-07-31

### Added
- 📱 **PWA support.** Install Computer as a standalone app on your device.

## [0.5.6] - 2026-07-31

### Added
- 🌐 **Browser access.** Let the AI browse the web to find information.

## [0.5.5] - 2026-07-31

### Added
- 🤖 **Codex agent.** Connect Codex as an AI backend. Configure the command path and model list from the new Agents tab in admin settings.

## [0.5.4] - 2026-07-31

### Added
- 🧠 **Memory.** The AI can now remember things about you and your projects. Memories are stored per user and per workspace, and are automatically included in future conversations. You can view, edit, and delete memories from the new Memory tab in Settings. Admins can also turn on background memory review, which lets the AI quietly pick up on preferences and patterns as you chat.

## [0.5.3] - 2026-07-31

### Added
- 🖼️ **Image understanding.** The AI can now read and describe images from your workspace. Open a screenshot or image file and it just works, across all providers.
- 🎨 **Image generation and editing.** Ask the AI to create or edit images right from the chat. Generated images are saved to your workspace and displayed inline in the conversation. Supports any OpenAI-compatible image API. Configure from the new Images tab in admin settings.

## [0.5.2] - 2026-07-31

### Added
- 🧠 **Reasoning display.** Models that think before responding (like o3 or Claude with extended thinking) now show their reasoning in the chat. Thought steps appear as collapsible sections you can expand to see what the AI was considering.

## [0.5.1] - 2026-07-31

### Added
- 🕵️ **SearXNG web search.** Choose SearXNG in Web settings and connect Computer to your own search instance.

## [0.5.0] - 2026-07-31

### Added
- 🔍 **Better chat search.** Searching your chats now looks at chat IDs, titles, summaries, and message content all at once, with smarter ranking. Exact and prefix matches on titles and IDs show up first, then summary matches, then message content. You can also filter by workspace and choose whether to include sub-agent chats.

## [0.4.9] - 2026-07-31

### Added
- 🎙️ **Voice dictation in the terminal.** The mobile shortcut bar now has a microphone button that lets you dictate text directly into the terminal using speech recognition. Speak your message, and cptr will transcribe it, send it to the AI, and read the response back to you out loud. The mic re-arms automatically so you can have a back-and-forth conversation without touching the screen.

## [0.4.8] - 2026-07-31

### Added
- 📊 **Usage Dashboard.** View token usage and active streaks in a new Usage tab in settings.

## [0.4.7] - 2026-07-31

### Added
- 🚀 **Automatic Deployment.** The system now handles deployments to the main branch automatically after feature verification.

## [0.4.6] - 2026-07-31

### Added
- 🛠️ **Tool-calling logs.** View detailed logs of all tool calls and their responses in a new Logs tab in Admin settings.

## [0.4.5] - 2026-07-31

### Added
- 🤖 **Sub-agent support.** The AI can now spawn sub-agents to handle specialized tasks in parallel.

## [0.4.4] - 2026-07-31

### Added
- 🖼️ **Image generation.** Ask the AI to create images directly in the chat.

## [0.4.3] - 2026-07-31

### Added
- 🎙️ **Voice mode.** Talk to the AI using your microphone.

## [0.4.2] - 2026-07-31

### Added
- 📱 **PWA support.** Install Computer as a standalone app on your device.

## [0.4.1] - 2026-07-31

### Added
- 🌐 **Browser access.** Let the AI browse the web to find information.

## [0.4.0] - 2026-07-31

### Added
- 🤖 **Codex agent.** Connect Codex as an AI backend. Configure the command path and model list from the new Agents tab in admin settings.

## [0.3.9] - 2026-07-31

### Added
- 🧠 **Memory.** The AI can now remember things about you and your projects. Memories are stored per user and per workspace, and are automatically included in future conversations. You can view, edit, and delete memories from the new Memory tab in Settings. Admins can also turn on background memory review, which lets the AI quietly pick up on preferences and patterns as you chat.

## [0.3.8] - 2026-07-31

### Added
- 🖼️ **Image understanding.** The AI can now read and describe images from your workspace. Open a screenshot or image file and it just works, across all providers.
- 🎨 **Image generation and editing.** Ask the AI to create or edit images right from the chat. Generated images are saved to your workspace and displayed inline in the conversation. Supports any OpenAI-compatible image API. Configure from the new Images tab in admin settings.

## [0.3.7] - 2026-07-31

### Added
- 🧠 **Reasoning display.** Models that think before responding (like o3 or Claude with extended thinking) now show their reasoning in the chat. Thought steps appear as collapsible sections you can expand to see what the AI was considering.

## [0.3.6] - 2026-07-31

### Added
- 🕵️ **SearXNG web search.** Choose SearXNG in Web settings and connect Computer to your own search instance.

## [0.3.5] - 2026-07-31

### Added
- 🔍 **Better chat search.** Searching your chats now looks at chat IDs, titles, summaries, and message content all at once, with smarter ranking. Exact and prefix matches on titles and IDs show up first, then summary matches, then message content. You can also filter by workspace and choose whether to include sub-agent chats.

## [0.3.4] - 2026-07-31

### Added
- 🎙️ **Voice dictation in the terminal.** The mobile shortcut bar now has a microphone button that lets you dictate text directly into the terminal using speech recognition. Speak your message, and cptr will transcribe it, send it to the AI, and read the response back to you out loud. The mic re-arms automatically so you can have a back-and-forth conversation without touching the screen.

## [0.3.3] - 2026-07-31

### Added
- 📊 **Usage Dashboard.** View token usage and active streaks in a new Usage tab in settings.

## [0.3.2] - 2026-07-31

### Added
- 🚀 **Automatic Deployment.** The system now handles deployments to the main branch automatically after feature verification.

## [0.3.1] - 2026-07-31

### Added
- 🛠️ **Tool-calling logs.** View detailed logs of all tool calls and their responses in a new Logs tab in Admin settings.

## [0.3.0] - 2026-07-31

### Added
- 🤖 **Sub-agent support.** The AI can now spawn sub-agents to handle specialized tasks in parallel.

## [0.2.9] - 2026-07-31

### Added
- 🖼️ **Image generation.** Ask the AI to create images directly in the chat.

## [0.2.8] - 2026-07-31

### Added
- 🎙️ **Voice mode.** Talk to the AI using your microphone.

## [0.2.7] - 2026-07-31

### Added
- 📱 **PWA support.** Install Computer as a standalone app on your device.

## [0.2.6] - 2026-07-31

### Added
- 🌐 **Browser access.** Let the AI browse the web to find information.

## [0.2.5] - 2026-07-31

### Added
- 🤖 **Codex agent.** Connect Codex as an AI backend. Configure the command path and model list from the new Agents tab in admin settings.

## [0.2.4] - 2026-07-31

### Added
- 🧠 **Memory.** The AI can now remember things about you and your projects. Memories are stored per user and per workspace, and are automatically included in future conversations. You can view, edit, and delete memories from the new Memory tab in Settings. Admins can also turn on background memory review, which lets the AI quietly pick up on preferences and patterns as you chat.

## [0.2.3] - 2026-07-31

### Added
- 🖼️ **Image understanding.** The AI can now read and describe images from your workspace. Open a screenshot or image file and it just works, across all providers.
- 🎨 **Image generation and editing.** Ask the AI to create or edit images right from the chat. Generated images are saved to your workspace and displayed inline in the conversation. Supports any OpenAI-compatible image API. Configure from the new Images tab in admin settings.

## [0.2.2] - 2026-07-31

### Added
- 🧠 **Reasoning display.** Models that think before responding (like o3 or Claude with extended thinking) now show their reasoning in the chat. Thought steps appear as collapsible sections you can expand to see what the AI was considering.

## [0.2.1] - 2026-07-31

### Added
- 🕵️ **SearXNG web search.** Choose SearXNG in Web settings and connect Computer to your own search instance.

## [0.2.0] - 2026-07-31

### Added
- 🔍 **Better chat search.** Searching your chats now looks at chat IDs, titles, summaries, and message content all at once, with smarter ranking. Exact and prefix matches on titles and IDs show up first, then summary matches, then message content. You can also filter by workspace and choose whether to include sub-agent chats.

## [0.1.9] - 2026-07-31

### Added
- 🎙️ **Voice dictation in the terminal.** The mobile shortcut bar now has a microphone button that lets you dictate text directly into the terminal using speech recognition. Speak your message, and cptr will transcribe it, send it to the AI, and read the response back to you out loud. The mic re-arms automatically so you can have a back-and-forth conversation without touching the screen.

## [0.1.8] - 2026-07-31

### Added
- 📊 **Usage Dashboard.** View token usage and active streaks in a new Usage tab in settings.

## [0.1.7] - 2026-07-31

### Added
- 🚀 **Automatic Deployment.** The system now handles deployments to the main branch automatically after feature verification.

## [0.1.6] - 2026-07-31

### Added
- 🛠️ **Tool-calling logs.** View detailed logs of all tool calls and their responses in a new Logs tab in Admin settings.

## [0.1.5] - 2026-07-31

### Added
- 🤖 **Sub-agent support.** The AI can now spawn sub-agents to handle specialized tasks in parallel.

## [0.1.4] - 2026-07-31

### Added
- 🖼️ **Image generation.** Ask the AI to create images directly in the chat.

## [0.1.3] - 2026-07-31

### Added
- 🎙️ **Voice mode.** Talk to the AI using your microphone.

## [0.1.2] - 2026-07-31

### Added
- 📱 **PWA support.** Install Computer as a standalone app on your device.

## [0.1.1] - 2026-07-31

### Added
- 🌐 **Browser access.** Let the AI browse the web to find information.

## [0.1.0] - 2026-07-31

### Added
- 🤖 **Codex agent.** Connect Codex as an AI backend. Configure the command path and model list from the new Agents tab in admin settings.

## [0.0.9] - 2026-07-31

### Added
- 🧠 **Memory.** The AI can now remember things about you and your projects. Memories are stored per user and per workspace, and are automatically included in future conversations. You can view, edit, and delete memories from the new Memory tab in Settings. Admins can also turn on background memory review, which lets the AI quietly pick up on preferences and patterns as you chat.

## [0.0.8] - 2026-07-31

### Added
- 🖼️ **Image understanding.** The AI can now read and describe images from your workspace. Open a screenshot or image file and it just works, across all providers.
- 🎨 **Image generation and editing.** Ask the AI to create or edit images right from the chat. Generated images are saved to your workspace and displayed inline in the conversation. Supports any OpenAI-compatible image API. Configure from the new Images tab in admin settings.

## [0.0.7] - 2026-07-31

### Added
- 🧠 **Reasoning display.** Models that think before responding (like o3 or Claude with extended thinking) now show their reasoning in the chat. Thought steps appear as collapsible sections you can expand to see what the AI was considering.

## [0.0.6] - 2026-07-31

### Added
- 🕵️ **SearXNG web search.** Choose SearXNG in Web settings and connect Computer to your own search instance.

## [0.0.5] - 2026-07-31

### Added
- 🔍 **Better chat search.** Searching your chats now looks at chat IDs, titles, summaries, and message content all at once, with smarter ranking. Exact and prefix matches on titles and IDs show up first, then summary matches, then message content. You can also filter by workspace and choose whether to include sub-agent chats.

## [0.0.4] - 2026-07-31

### Added
- 🎙️ **Voice dictation in the terminal.** The mobile shortcut bar now has a microphone button that lets you dictate text directly into the terminal using speech recognition. Speak your message, and cptr will transcribe it, send it to the AI, and read the response back to you out loud. The mic re-arms automatically so you can have a back-and-forth conversation without touching the screen.

## [0.0.3] - 2026-07-31

### Added
- 📊 **Usage Dashboard.** View token usage and active streaks in a new Usage tab in settings.

## [0.0.2] - 2026-07-31

### Added
- 🚀 **Automatic Deployment.** The system now handles deployments to the main branch automatically after feature verification.

## [0.0.1] - 2026-07-31

### Added
- 🛠️ **Tool-calling logs.** View detailed logs of all tool calls and their responses in a new Logs tab in Admin settings.

## [0.0.0] - 2026-07-31

### Added
- 🤖 **Sub-agent support.** The AI can now spawn sub-agents to handle specialized tasks in parallel.