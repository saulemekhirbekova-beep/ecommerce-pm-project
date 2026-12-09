# Uptime Kuma

Мониторинг іске қосылмады. Контейнер тексерілмеді. `http://localhost:3001` ашылғаны расталмады. Төмендегі қадамдар нұсқау.

## Docker қозғалтқышы

```powershell
docker version
docker info
```

Күтіледі: Client және Server нұсқасы шығады, `docker info` қатесіз аяқталады.

Қате `dockerDesktopLinuxEngine` немесе `cannot find the file` болса, Docker қозғалтқышы қосылмаған. Контейнерді іске қоспаңыз. Алдымен Docker Desktop ашық тұруы керек. Осы зертханада қозғалтқыш жауап бермеді.

## Контейнер

Қозғалтқыш жауап бергеннен кейін:

```powershell
docker run -d --restart=always -p 3001:3001 -v uptime-kuma:/app/data --name uptime-kuma louislam/uptime-kuma:1
docker ps --filter name=uptime-kuma
```

Күтіледі: `docker ps` жолында `uptime-kuma` және `0.0.0.0:3001->3001/tcp`.

Аты бос емес десе:

```powershell
docker ps -a --filter name=uptime-kuma
docker start uptime-kuma
```

`docker ps` бос болса, контейнер тұрған жоқ. Мониторинг жұмыс істейді деп жазбаңыз.

## Бет

Браузерде `http://localhost:3001`.

Тексеру:

```powershell
Invoke-WebRequest http://127.0.0.1:3001 -UseBasicParsing | Select-Object StatusCode
```

Күй 200 болса ғана бет ашылды деп жазыңыз. Бұл команда осы зертханада сәтті өткен жоқ.

Бірінші ашылуда бағдарлама әкімші аты мен құпия сөзін сұрайды. Оны сол компьютердегі адам өзі қояды. Дайын құпия сөз жоқ.

## HTTP тексеруін қосу

1. `Add New Monitor`.
2. Түрі: HTTP(s).
3. Аты: кофейня стенді.
4. Мекенжай: стендтің толық сілтемесі. Жария мекенжай жоқ. Жергілікті `http://127.0.0.1:8080/` тек сол компьютерде `node server.js` тұрғанда жауап береді. Ол жария стенд емес.
5. Heartbeat Interval: 60 секунд.
6. Accepted Status Codes: 200.
7. Save.
8. Бірінші жауаптан кейін жасыл немесе қызыл күйдің скриншотын сақтаңыз.

Скриншот осы құжатқа қойылмады. Тексеру жазбасы жоқ.
