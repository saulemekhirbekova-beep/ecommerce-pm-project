// NFR-01, ЛЗ 4: тапсырыс тізімі, 500 жазба, мақсат p95 ≤ 1,0 с.
// Тексеру әдісі сол құжатта: 20 виртуалды пайдаланушы, 1 минут.
// Тапсырыс тізімінің HTTP жолы жоқ. Сценарий http://127.0.0.1:8080/ басты бетін ашады.
// 500 жазба бұл файлда жасалмайды. p95 ≤ 1000 мс сол мақсаттан.
// Нәтиже жазылмайды, k6 іске қосылғанша.
// Іске қосу: docs/lab11/load-test.md

import http from "k6/http";
import { check, sleep } from "k6";

const base = __ENV.BASE_URL || "http://127.0.0.1:8080";

export const options = {
  vus: 20,
  duration: "1m",
  thresholds: {
    http_req_duration: ["p(95)<=1000"],
  },
};

export default function () {
  const response = http.get(`${base}/`);
  check(response, { "басты бет 200": (item) => item.status === 200 });
  sleep(1);
}
