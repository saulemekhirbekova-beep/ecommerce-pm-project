// NFR-01: тапсырыс тізімінің мақсаты p95 ≤ 1000 мс.
// Тапсырыс тізімінің HTTP жолы жоқ. Сондықтан осы сценарий басты бетті өлшейді.
// 500 жазбалық тізімнің өзі бұл файлда өлшенбейді.
// Іске қосу: k6 run tests/load/static_page.js
// Нәтиже осы зертханада жазылмады, k6 осы компьютерде жеке тексеріледі.

import http from "k6/http";
import { check, sleep } from "k6";

const base = __ENV.BASE_URL || "http://127.0.0.1:8080";

export const options = {
  vus: 20,
  duration: "1m",
  thresholds: {
    http_req_failed: ["rate<0.01"],
    http_req_duration: ["p(95)<1000"],
  },
};

export default function () {
  const response = http.get(`${base}/`);
  check(response, { "басты бет 200": (item) => item.status === 200 });
  sleep(1);
}
