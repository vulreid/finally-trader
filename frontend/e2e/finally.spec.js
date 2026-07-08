const { expect, test } = require("@playwright/test");

const API_BASE = process.env.E2E_API_BASE ?? "http://localhost:8200";

async function signInWithFreshUser(page, request) {
  const stamp = Date.now();
  const email = `e2e-${stamp}@example.com`;
  const response = await request.post(`${API_BASE}/api/auth/signup`, {
    data: {
      name: "E2E Trader",
      email,
      password: "password"
    }
  });
  expect(response.ok()).toBeTruthy();
  const auth = await response.json();
  await page.addInitScript(
    ({ token, user }) => {
      window.localStorage.setItem("finally-token", token);
      window.localStorage.setItem("finally-user", JSON.stringify(user));
    },
    {
      token: auth.token,
      user: { email: auth.email, name: auth.name }
    }
  );
}

test("renders live trading workstation and streams ticks", async ({ page, request }) => {
  await signInWithFreshUser(page, request);
  await page.goto("/");

  await expect(page.locator(".portfolio-panel").getByText("Portfolio", { exact: true })).toBeVisible();
  await expect(page.locator(".watchlist-panel").getByText("Watchlist", { exact: true })).toBeVisible();
  await expect(page.getByText("Live SSE")).toBeVisible();
  await expect(page.getByText("PORTFOLIO HEAT MAP")).toBeVisible();
  await expect(page.getByText("PORTFOLIO P&L")).toBeVisible();
  await expect(page.getByPlaceholder("Add ticker")).toBeVisible();
  await expect(page.locator(".quote-row").first()).toHaveClass(/flash-(up|down)/, {
    timeout: 12_000
  });
});

test("supports watchlist add, trade ticket, and assistant summary", async ({ page, request }) => {
  await signInWithFreshUser(page, request);
  await page.goto("/");

  const ticker = `Z${Date.now().toString().slice(-5)}`;
  await page.getByPlaceholder("Add ticker").fill(ticker);
  await page.locator(".watchlist-form .icon-button").click();
  await expect(page.locator(".notice")).toContainText(`${ticker} added to the watchlist.`);
  await expect(page.locator(".quote-row").filter({ hasText: ticker })).toBeVisible();

  await page.locator(".trade-form select").selectOption("AAPL");
  await page.locator(".trade-form input[name='quantity']").fill("1");
  await page.getByRole("button", { name: "Preview & Execute" }).click();
  await expect(page.getByText("Bought 1 AAPL.")).toBeVisible();
  await expect(page.locator(".trade-row").filter({ hasText: "AAPL" })).toBeVisible();

  await page.locator(".assistant-form input").fill("summarize my allocation");
  await page.locator(".assistant-form .icon-button").click();
  await expect(page.locator(".notice")).toContainText("Portfolio", { timeout: 15_000 });
});
