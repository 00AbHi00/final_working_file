//watchlist.js - Updated for stock_simulation_final database
const express = require('express');
const { Pool } = require('pg');

const router = express.Router();

// PostgreSQL connection - Updated database name
const pool = new Pool({
  user: 'postgres',
  host: 'localhost',
  database: 'stock_simulation_final', // Changed from 'Stock'
  password: '1234',
  port: 5432,
});

// Middleware to check if user is logged in
function requireLogin(req, res, next) {
  if (!req.session.user) return res.status(401).send('Unauthorized');
  next();
}

// Create new watchlist entry
router.post('/', requireLogin, async (req, res) => {
  try {
    const { stock_symbol_name, per_unit_cost, units, alert_unit_price } = req.body;

    const result = await pool.query(
      `INSERT INTO watchlist 
       (user_id, stock_symbol_name, per_unit_cost, units, alert_unit_price)
       VALUES ($1, $2, $3, $4, $5) RETURNING *`,
      [req.session.user.uid, stock_symbol_name, per_unit_cost, units, alert_unit_price]
    );

    res.status(201).json(result.rows[0]);
  } catch (err) {
    console.error(err);
    if (err.code === '23505') { // unique constraint violation
      res.status(409).json({ error: 'Stock already in watchlist' });
    } else {
      res.status(500).send('Insert failed');
    }
  }
});

// Get all watchlist entries for logged-in user
router.get('/all', requireLogin, async (req, res) => {
  try {
    const result = await pool.query(
      'SELECT * FROM watchlist WHERE user_id = $1 ORDER BY wid ASC',
      [req.session.user.uid]
    );
    res.json(result.rows);
  } catch (err) {
    console.error(err);
    res.status(500).send('Error fetching data');
  }
});

// Delete watchlist entry by wid
router.delete('/:wid', requireLogin, async (req, res) => {
  try {
    const { wid } = req.params;
    const result = await pool.query(
      'DELETE FROM watchlist WHERE wid = $1 AND user_id = $2',
      [wid, req.session.user.uid]
    );
    
    if (result.rowCount === 0) {
      return res.status(404).json({ error: 'Watchlist entry not found' });
    }
    
    res.sendStatus(204);
  } catch (err) {
    console.error(err);
    res.status(500).send('Delete failed');
  }
});

// Update watchlist entry by wid
router.put('/:wid', requireLogin, async (req, res) => {
  console.log('Update request:', req.body);
  try {
    const { wid } = req.params;
    const { stock_symbol_name, per_unit_cost, units, alert_unit_price } = req.body;

    const result = await pool.query(
      `UPDATE watchlist
       SET stock_symbol_name = $1, per_unit_cost = $2, units = $3, alert_unit_price = $4, updated_at = CURRENT_TIMESTAMP
       WHERE wid = $5 AND user_id = $6
       RETURNING *`,
      [stock_symbol_name, per_unit_cost, units, alert_unit_price, wid, req.session.user.uid]
    );
    
    if (result.rowCount === 0) {
      return res.status(404).json({ error: 'Watchlist entry not found' });
    }
    
    res.json(result.rows[0]);
  } catch (err) {
    console.error(err);
    res.status(500).send('Update failed');
  }
});

// Get logged-in user info (username, name, and email)
router.get('/me', requireLogin, async (req, res) => {
  try {
    const result = await pool.query(
      'SELECT uid, username, name, email FROM users WHERE uid = $1',
      [req.session.user.uid]
    );

    if (result.rows.length === 0) {
      return res.status(404).json({ error: 'User not found' });
    }

    res.json(result.rows[0]);
  } catch (err) {
    console.error(err);
    res.status(500).json({ error: 'Failed to fetch user info' });
  }
});

// Get user's portfolio summary (from trading system)
router.get('/portfolio', requireLogin, async (req, res) => {
  try {
    const result = await pool.query(
      'SELECT * FROM portfolio WHERE user_id = $1 ORDER BY symbol ASC',
      [req.session.user.uid]
    );
    res.json(result.rows);
  } catch (err) {
    console.error(err);
    res.status(500).json({ error: 'Failed to fetch portfolio' });
  }
});

// Get user's transaction history
router.get('/transactions', requireLogin, async (req, res) => {
  try {
    const limit = parseInt(req.query.limit) || 50;
    const offset = parseInt(req.query.offset) || 0;
    
    const result = await pool.query(
      `SELECT * FROM transaction_history 
       WHERE user_id = $1 
       ORDER BY transaction_date DESC, created_at DESC 
       LIMIT $2 OFFSET $3`,
      [req.session.user.uid, limit, offset]
    );
    res.json(result.rows);
  } catch (err) {
    console.error(err);
    res.status(500).json({ error: 'Failed to fetch transactions' });
  }
});

// Logout endpoint
router.post('/logout', (req, res) => {
  req.session.destroy((err) => {
    if (err) {
      console.error(err);
      return res.status(500).json({ error: 'Logout failed' });
    }
    res.clearCookie('connect.sid');
    res.json({ message: 'Logged out successfully' });
  });
});

module.exports = router;