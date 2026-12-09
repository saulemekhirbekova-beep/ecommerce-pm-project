# Gitleaks есебі

Күні: 2026-12-09. Құрал: Gitleaks 8.30.1, GitHub Releases, Windows 64-bit.

## Неге Docker емес

Docker қызметі қосылмаған. `dockerDesktopLinuxEngine` құбыры табылмады. Контейнер командасы орындалмады.

Қолмен жолы:

```powershell
docker run --rm -v "${PWD}:/path" zricethezav/gitleaks:latest detect -s /path -v
```

Осы жолы орындалған команда:

```powershell
gitleaks.exe detect -s <репозиторий түбірі> --report-format json --report-path %TEMP%\lz7-gitleaks.json --redact --exit-code 0
```

## Нәтиже

Шығу мәтіні: `no leaks found`. 20 commit қаралды. Салыстырылған көлем шамамен 412172 байт. JSON есеп бос тізім, 3 байт.

Құпия мән табылмады, сондықтан токен кері қайтарылмады және тарих тазаланбады. `кофейня/ai-config.local.json` дискіде жоқ. `.gitignore` мыналарды тарихтан тыс қалдырады: `scripts/node_modules/`, `scripts/models/*.gguf`, `кофейня/ai-config.local.json`.

Шектеу: Gitleaks `finmodel.ods` git blob-ын оқи алмады. Журнал жолы: `unsupported filetype` және `unable to read files to diff`. Сол объект толық салыстырылмады. Бұл құпия табылды деген сөз емес. Сканердің сол файлдағы тарихы толық емес.

Келесі commit алдында сол команданы қайта қосу керек. Табылса, мәнді осы құжатқа көшірмей, токенді GitHub-та кері қайтарып, жаңасын GitHub Secrets-ке салу керек. Файлды өшіру ескі commit-тегі мәнді жоймайды.
