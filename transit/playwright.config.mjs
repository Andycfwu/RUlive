import { defineConfig } from "@playwright/test";
export default defineConfig({
  testMatch: "**/*.spec.mjs",
  outputDir: ".test-results",
  use: {
    baseURL: process.env.TEST_URL || "http://127.0.0.1:4188",
    viewport: { width: 390, height: 844 },
    hasTouch: true,
    isMobile: true,
  },
  projects: [
    {
      name: "chromium",
      use: {
        browserName: "chromium",
        launchOptions: {
          executablePath: process.env.CHROME_PATH,
          args: ["--enable-unsafe-swiftshader"],
        },
      },
    },
    {
      name: "webkit",
      use: {
        browserName: "webkit",
        launchOptions: { executablePath: process.env.WEBKIT_PATH },
      },
    },
  ],
});
