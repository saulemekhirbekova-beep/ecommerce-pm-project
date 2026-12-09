const { defineConfig } = require("@playwright/test");

module.exports = defineConfig({
  testDir: "tests/e2e",
  timeout: 30000,
  use: { baseURL: "http://127.0.0.1:8080" },
  webServer: {
    command: "node server.js",
    cwd: "кофейня",
    url: "http://127.0.0.1:8080",
    reuseExistingServer: true,
    timeout: 20000,
  },
});
