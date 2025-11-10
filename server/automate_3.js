//automate_3.js - Updated for stock_simulation_final database

// run: node --env-file=.env automate_3.js
// Opens the updated file and checks alerts

const fs = require('fs');
const path = require('path');
const { parse } = require('csv-parse/sync');
const { Pool } = require('pg');
const { Resend } = require('resend');

// Initialize Postgres Pool - Updated database name
const pool = new Pool({
  connectionString: 'postgresql://postgres:1234@localhost:5432/stock_simulation_final',
});

// Initialize Resend with your API key from env variable
const resend = new Resend(process.env.RESEND_API);

// Read and parse CSV with relaxed quotes option
const csvPath = path.join(__dirname, 'updated_data.csv');
const csvContent = fs.readFileSync(csvPath, 'utf-8');

const records = parse(csvContent, {
  columns: true,
  skip_empty_lines: true,
  relax_column_count: true,
  relax_quotes: true,
});

// Get latest business date
const allDates = [...new Set(records.map(row => row['Business Date']))].filter(Boolean);
const latestDate = allDates.sort().reverse()[0];
const latestData = records.filter(row => row['Business Date'] === latestDate);

console.log(`Using data for: ${latestDate}`);

async function checkAlerts() {
  try {
    // Updated query to use new schema
    const query = `
      SELECT 
        w.stock_symbol_name, 
        w.alert_unit_price, 
        w.per_unit_cost,
        w.units,
        u.email AS user_email,
        u.username,
        u.name
      FROM watchlist w
      JOIN users u ON w.user_id = u.uid
    `;

    const result = await pool.query(query);

    const userAlerts = {};

    for (const { stock_symbol_name, alert_unit_price, per_unit_cost, units, user_email, username, name } of result.rows) {
      const match = latestData.find(row =>
        row['Symbol'] === stock_symbol_name || row['Security Name'] === stock_symbol_name
      );

      if (!match) {
        console.warn(`No match found in CSV for: ${stock_symbol_name}`);
        continue;
      }

      const currentPrice = parseFloat(match['Last Updated Price']);
      const alertPrice = parseFloat(alert_unit_price);
      const costPrice = parseFloat(per_unit_cost);
      const numberOfUnits = parseFloat(units);

      if (isNaN(currentPrice) || isNaN(alertPrice)) {
        console.warn(`Price data missing for: ${stock_symbol_name}`);
        continue;
      }

      if (currentPrice > alertPrice) {
        console.log(`ALERT: ${stock_symbol_name} is ABOVE alert (${currentPrice} > ${alertPrice})`);

        if (!userAlerts[user_email]) {
          userAlerts[user_email] = {
            alerts: [],
            name: name || username
          };
        }

        userAlerts[user_email].alerts.push({
          symbol: stock_symbol_name,
          costPrice,
          currentPrice,
          units: numberOfUnits
        });
      } else {
        console.log(`OK: ${stock_symbol_name} is within range (${currentPrice} <= ${alertPrice})`);
      }
    }

    // Send consolidated email per user
    for (const [email, data] of Object.entries(userAlerts)) {
      await sendStockAlertEmail(email, data.alerts, data.name);
    }

    console.log(`\n Alert check completed. Sent emails to ${Object.keys(userAlerts).length} user(s).`);

  } catch (err) {
    console.error('Error checking alerts:', err);
  } finally {
    await pool.end();
  }
}

// Updated sendStockAlertEmail function
async function sendStockAlertEmail(toEmail, alerts, userName) {
  let stocksHtml = alerts.map(({ symbol, costPrice, currentPrice, units }) => {
    const profitPerUnit = currentPrice - costPrice;
    const totalProfit = profitPerUnit * units;
    const profitPercent = (profitPerUnit / costPrice) * 100;

    const profitColor = totalProfit >= 0 ? '#28a745' : '#dc3545';

    return `
      <li style="margin-bottom: 15px; padding: 10px; background-color: #f8f9fa; border-left: 4px solid ${profitColor};">
        <strong style="font-size: 18px;">${symbol}</strong><br>
        <table style="margin-top: 8px; width: 100%;">
          <tr>
            <td><strong>Cost Price:</strong></td>
            <td>Rs. ${costPrice.toFixed(2)}</td>
          </tr>
          <tr>
            <td><strong>Current Price:</strong></td>
            <td>Rs. ${currentPrice.toFixed(2)}</td>
          </tr>
          <tr>
            <td><strong>Units Owned:</strong></td>
            <td>${units}</td>
          </tr>
          <tr style="color: ${profitColor};">
            <td><strong>Total P/L:</strong></td>
            <td>Rs. ${totalProfit.toFixed(2)} (${profitPercent.toFixed(2)}% per unit)</td>
          </tr>
        </table>
      </li>
    `;
  }).join("");

  const emailHtml = `
    <!DOCTYPE html>
    <html>
    <head>
      <style>
        body { font-family: Arial, sans-serif; line-height: 1.6; }
        .container { max-width: 600px; margin: 0 auto; }
        h2 { color: #333; }
        ul { list-style-type: none; padding: 0; }
        .footer { margin-top: 20px; padding: 10px; background-color: #f0f0f0; text-align: center; font-size: 12px; }
      </style>
    </head>
    <body>
      <div class="container">
        <h2>🚨 Stock Alert - ${alerts.length} Stock(s) Above Alert Price</h2>
        <p>Hello ${userName || 'there'},</p>
        <p>The following stocks in your watchlist have exceeded your alert price:</p>
        <ul>${stocksHtml}</ul>
        <p>This is a good time to review your investments and consider taking action!</p>
        <div class="footer">
          <p>This is an automated message from Stock Simulation System</p>
          <p>Database: stock_simulation_final</p>
        </div>
      </div>
    </body>
    </html>
  `;

  try {
    const data = await resend.emails.send({
      from: 'AbhishekSilwal@abhisheksilwal.com.np',
      to: toEmail,
      subject: `🚨 Stock Alert: ${alerts.length} stock(s) above alert price`,
      html: emailHtml,
    });
    console.log(`✅ Email sent to ${toEmail} for ${alerts.length} stock(s):`, data.id);
  } catch (error) {
    console.error(`❌ Error sending email to ${toEmail}:`, error);
  }
}

checkAlerts();