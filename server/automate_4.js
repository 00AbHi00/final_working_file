//automate_4.js - Updated for stock_simulation_final database

// node --env-file=.env automate_4.js
const puppeteer = require("puppeteer-extra");
const StealthPlugin = require("puppeteer-extra-plugin-stealth");
puppeteer.use(StealthPlugin());

const fs = require("fs");
const path = require("path");
const { Pool } = require("pg");
const { Resend } = require("resend");

(async () => {
  // DB pool - Updated database name
  const pool = new Pool({
    user: "postgres",
    host: "localhost",
    database: "stock_simulation_final", // Changed from 'Stock'
    password: "1234",
    port: 5432,
  });

  const browser = await puppeteer.launch({
    headless: false,
    args: [
      "--no-sandbox",
      "--disable-setuid-sandbox",
      "--disable-blink-features=AutomationControlled",
      "--disable-web-security",
      "--disable-features=IsolateOrigins,site-per-process",
    ],
  });

  const page = await browser.newPage();

  // Set a realistic viewport
  await page.setViewport({ width: 1920, height: 1080 });

  // Set a real user agent
  await page.setUserAgent(
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
  );

  // Set additional headers
  await page.setExtraHTTPHeaders({
    "Accept-Language": "en-US,en;q=0.9",
    Accept:
      "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
  });

  console.log("Navigating to page...");
  await page.goto("https://nepsealpha.com/investment-calandar/ipo", {
    waitUntil: "networkidle2",
    timeout: 60000,
  });

  console.log("Waiting for table to load...");

  // Wait for the DataTable to initialize and populate
  try {
    await page.waitForFunction(
      () => {
        const table = document.querySelector("#DataTables_Table_0");
        if (!table) return false;
        const rows = table.querySelectorAll("tbody tr");
        return rows.length > 0;
      },
      { timeout: 30000 }
    );

    console.log("Table loaded with data!");
  } catch (error) {
    console.error("Table did not load with data. Trying alternative wait...");

    // Alternative: wait longer and check again
    await new Promise((resolve) => setTimeout(resolve, 5000));

    const hasRows = await page.evaluate(() => {
      const table = document.querySelector("#DataTables_Table_0");
      return table ? table.querySelectorAll("tbody tr").length : 0;
    });

    if (hasRows === 0) {
      console.error("Still no rows found. Taking screenshot...");
      await page.screenshot({ path: "error_screenshot.png", fullPage: true });
      await browser.close();
      await pool.end();
      return;
    }
  }

  // Additional wait for any animations/loading
  await new Promise((resolve) => setTimeout(resolve, 2000));

  const ipoData = await page.evaluate(() => {
    const rows = document.querySelectorAll("#DataTables_Table_0 tbody tr");
    const data = [];

    const Registered_Meroshare_Users = 6135325;
    const minimum_share = 10;

    rows.forEach((row) => {
      const cols = row.querySelectorAll("td");
      if (cols.length >= 6) {
        const totalUnits =
          parseInt(cols[1]?.innerText.trim().replace(/,/g, "")) || 0;

        const estimatedShareToApply = Math.max(
          minimum_share,
          Math.floor(totalUnits / Registered_Meroshare_Users)
        );

        const probability = totalUnits / Registered_Meroshare_Users;

        const today = new Date();
        const closingDateStr = cols[3]?.innerText.trim();
        const closingDate = new Date(closingDateStr);
        const timeDiff = closingDate - today;
        const daysRemaining = Math.ceil(timeDiff / (1000 * 60 * 60 * 24));

        const companyElement = cols[0].querySelector("b") || cols[0];
        const companyName = companyElement.innerText.trim();

        data.push({
          company: companyName,
          units: cols[1]?.innerText.trim(),
          issueOpen: cols[2]?.innerText.trim(),
          issueClose: closingDateStr,
          status: cols[5]?.innerText.trim(),
          share_to_apply: estimatedShareToApply,
          probability: probability.toFixed(10),
          days_remaining: daysRemaining >= 0 ? daysRemaining : 0,
        });
      }
    });

    return data;
  });

  console.log("IPO Data scraped:", ipoData.length, "items");
  if (ipoData.length > 0) {
    console.log("First item:", ipoData[0]);
  }

  const openIPOs = ipoData.filter((ipo) => ipo.status.toLowerCase() === "open");

  console.log("Open IPOs found:", openIPOs.length);

  const dirPath = path.join(__dirname, "ipo");
  const dataFilePath = path.join(dirPath, "data.json");
  const logFilePath = path.join(dirPath, "log.json");

  if (!fs.existsSync(dirPath)) {
    fs.mkdirSync(dirPath);
  }

  // overwrite data.json
  fs.writeFileSync(dataFilePath, JSON.stringify(openIPOs, null, 2), "utf-8");

  // append to log.json
  let logs = [];
  if (fs.existsSync(logFilePath)) {
    try {
      logs = JSON.parse(fs.readFileSync(logFilePath, "utf-8"));
    } catch {
      logs = [];
    }
  }
  logs.push({ timestamp: new Date().toISOString(), openIPOs });
  fs.writeFileSync(logFilePath, JSON.stringify(logs, null, 2), "utf-8");

  // Only proceed with email if there are open IPOs
  if (openIPOs.length === 0) {
    console.log("No open IPOs found, skipping email sending.");
    await browser.close();
    await pool.end();
    return;
  }

  // fetch all users from DB - Updated query
  const client = await pool.connect();
  let emails = [];
  try {
    const res = await client.query(
      "SELECT email, name, username FROM users WHERE email IS NOT NULL"
    );
    emails = res.rows.map((row) => ({
      email: row.email,
      name: row.name || row.username
    }));
  } catch (err) {
    console.error("DB Error:", err);
  } finally {
    client.release();
  }

  if (emails.length === 0) {
    console.log("No user emails found, skipping email sending.");
    await browser.close();
    await pool.end();
    return;
  }

  // Send email only if there are open IPOs
  const resend = new Resend(process.env.RESEND_API);

  const formattedTable = openIPOs
    .map(
      (ipo) => `
        <tr style="border-bottom: 1px solid #ddd;">
          <td style="padding: 8px;">${ipo.company}</td>
          <td style="padding: 8px;">${ipo.units}</td>
          <td style="padding: 8px;">${ipo.issueOpen}</td>
          <td style="padding: 8px;">${ipo.issueClose}</td>
          <td style="padding: 8px;"><span style="background-color: #28a745; color: white; padding: 2px 8px; border-radius: 3px;">${ipo.status}</span></td>
          <td style="padding: 8px;">${ipo.share_to_apply}</td>
          <td style="padding: 8px;">${(parseFloat(ipo.probability) * 100).toFixed(2)}%</td>
          <td style="padding: 8px;">${ipo.days_remaining}</td>
        </tr>`
    )
    .join("");

  const htmlContent = `
    <!DOCTYPE html>
    <html>
    <head>
      <style>
        body { font-family: Arial, sans-serif; line-height: 1.6; }
        .container { max-width: 800px; margin: 0 auto; padding: 20px; }
        h2 { color: #333; }
        table { width: 100%; border-collapse: collapse; margin: 20px 0; }
        th { background-color: #333; color: white; padding: 10px; text-align: left; }
        td { padding: 8px; }
        .footer { margin-top: 20px; padding: 15px; background-color: #dc3545; color: white; text-align: center; border-radius: 5px; }
      </style>
    </head>
    <body>
      <div class="container">
        <h2>📈 Latest IPO Updates - ${openIPOs.length} Open IPO(s)</h2>
        <p>Hello,</p>
        <p>Here are the currently open IPOs available for investment:</p>
        <table border="1" cellspacing="0" cellpadding="5">
          <thead>
            <tr>
              <th>Company</th>
              <th>Units</th>
              <th>Issue Open</th>
              <th>Issue Close</th>
              <th>Status</th>
              <th>Recommended Shares</th>
              <th>Win Probability</th>
              <th>Days Remaining</th>
            </tr>
          </thead>
          <tbody>${formattedTable}</tbody>
        </table>
        <div class="footer">
          <strong>⚠️ This is an automated message - Please don't reply</strong>
          <p style="margin: 5px 0 0 0;">Stock Simulation System - Database: stock_simulation_final</p>
        </div>
      </div>
    </body>
    </html>
  `;

  try {
    // Send email to each user individually
    for (const userData of emails) {
      try {
        await resend.emails.send({
          from: "ipo-tracker@abhisheksilwal.com.np",
          to: userData.email,
          subject: `📈 ${openIPOs.length} Open IPO(s) - Latest Updates`,
          html: htmlContent,
        });
        console.log(`✅ Sent to: ${userData.email} (${userData.name})`);
        // optional delay between sends to avoid rate limits
        await new Promise((resolve) => setTimeout(resolve, 1000));
      } catch (error) {
        console.error(`❌ Error sending to ${userData.email}:`, error.message);
      }
    }

    console.log(`\nIPO update email sent to ${emails.length} user(s).`);
  } catch (error) {
    console.error("Error sending emails:", error);
  }

  console.log("Script completed successfully!");
  await browser.close();
  await pool.end();
})();