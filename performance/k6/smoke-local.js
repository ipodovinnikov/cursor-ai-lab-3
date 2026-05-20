/**
 * Smoke + latency thresholds against a local API (started in CI before k6).
 * Tune thresholds for your SLO; values here are conservative for a tiny Flask app.
 */
import http from "k6/http";
import { check, sleep } from "k6";
import { Trend, Rate } from "k6/metrics";

const healthLatency = new Trend("health_latency_ms");
const healthFailures = new Rate("health_failures");

export const options = {
  vus: 5,
  duration: "20s",
  thresholds: {
    http_req_failed: ["rate<0.01"],
    http_req_duration: ["p(95)<500"],
    health_failures: ["rate<0.01"],
  },
};

const BASE = __ENV.BASE_URL || "http://127.0.0.1:5000";

export default function () {
  const res = http.get(`${BASE}/api/v1/health`);
  healthLatency.add(res.timings.duration);
  const ok = check(res, {
    "status 200": (r) => r.status === 200,
  });
  healthFailures.add(!ok);
  sleep(0.05);
}
