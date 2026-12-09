# Қолданба ашылмаса

Бұл нұсқаулықты екінші адам жүргізген жоқ. Команда бір адам. Сондықтан «кім тексерді» және «неше минутта өтті» жоқ.

## Белгі

Браузер `http://localhost:8080` ашқанда бет шықпайды немесе PowerShell `node server.js` қатемен тоқтайды.

## Тексеру

PowerShell:

```powershell
node -v
npm -v
Get-NetTCPConnection -LocalPort 8080 -ErrorAction SilentlyContinue | Select-Object State, OwningProcess
cd "C:\Users\User\Downloads\проект гитхаб2\кофейня"
npm ls --depth=0
```

`node -v` нөмір көрсетпесе, Node.js орнатылмаған. Орнату осы нұсқаулықтың сыртында.

`OwningProcess` нөмір көрсетсе, 8080 бос емес.

## Журнал

`node server.js` шығаратын соңғы жолды қалдырады. `EADDRINUSE` порт бос емес дегенді білдіреді. `Cannot find module` жетіспейтін файлдың атын көрсетеді. Жолды қысқартпай көшіреді.

## Қалпына келтіру

```powershell
cd "C:\Users\User\Downloads\проект гитхаб2\кофейня"
node server.js
```

Порт бос болмаса, сол процестің нөмірін біліп, тоқтатады:

```powershell
Stop-Process -Id <нөмір>
node server.js
```

`<нөмір>` орнына `OwningProcess` мәнін қояды. Бөтен процесті тоқтатпайды.

Тәуелділік жоқ десе:

```powershell
cd "C:\Users\User\Downloads\проект гитхаб2\кофейня"
npm install
node server.js
```

`кофейня` қалтасында жұмыс тәуелділігі жоқ. `npm install` бос қалтаны толтырмайды. Модель файлы жоқ болса, бет ашылады, пікірді оқу ғана қате мәтін көрсетеді.

## Кейін тексеру

Басқа PowerShell терезесі:

```powershell
Invoke-WebRequest http://127.0.0.1:8080/api/ai/health | Select-Object StatusCode, Content
```

Күй 200 және жауапта `provider` бар. Браузерде кіру терезесі көрінеді.

## Эскалация

Басқа кезекші жоқ. 15 минутта 200 шықпаса, соңғы қате жолын GitHub Issue-ға жазады. Ойдан шығарылған телефон жоқ.
