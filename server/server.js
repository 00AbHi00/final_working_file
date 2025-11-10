//server.js - Updated for stock_simulation_final database

const express = require('express');
const session = require('express-session');
const bcrypt = require('bcrypt');
const crypto = require('crypto'); // For SHA256 password verification
const bodyParser = require('body-parser');
const path = require('path');
const { Pool } = require('pg');

const watchlistRoutes = require('./watchlist'); // Import router

const app = express();
const port = 8000;

// Middleware
app.use(express.static('frontend'));
app.use(bodyParser.urlencoded({ extended: true }));
app.use(bodyParser.json());

app.use(
  session({
    secret: 'askdjaklsdfajdlfad', 
    resave: false,
    saveUninitialized: true,
    cookie: { 
      maxAge: 1000 * 60 * 60, // 1 hour
      secure: false, // Set to true in production with HTTPS
      httpOnly: true
    },
  })
);

// DB connection
const pool = new Pool({
  user: 'postgres',
  host: 'localhost',
  database: 'stock_simulation_final',
  password: '1234',
  port: 5432,
});

// Middleware to check login
function requireLogin(req, res, next) {
  if (!req.session.user) {
    return res.redirect('/login-username');
  }
  next();
}

// Home page
app.get('/', (req, res) => {
  if (req.session.user) {
    return res.redirect('/update');
  }
  res.sendFile(path.join(__dirname, 'frontend', 'home.html'));
});

// Login - Supports both username and email
app.post('/api/login', async (req, res) => {
  const { identifier, password } = req.body;
  
  if (!identifier || !password) {
    return res.status(400).json({ error: 'Username/Email and password required' });
  }
  
  try {
    // Check if identifier is email or username
    const isEmail = identifier.includes('@');
    
    // Query using either email or username
    const query = isEmail 
      ? 'SELECT * FROM users WHERE email = $1'
      : 'SELECT * FROM users WHERE username = $1';
    
    const result = await pool.query(query, [identifier]);
    
    if (result.rows.length === 0) {
      return res.status(400).json({ error: 'User not found' });
    }

    const user = result.rows[0];
    
    // Verify password - handle both SHA256 (from Streamlit) and bcrypt
    let valid = false;
    
    // First, try SHA256 hash (from Streamlit)
    const sha256Hash = crypto.createHash('sha256').update(password).digest('hex');
    if (sha256Hash === user.password) {
      valid = true;
    } else {
      // If SHA256 fails, try bcrypt (for future compatibility)
      try {
        valid = await bcrypt.compare(password, user.password);
      } catch (bcryptErr) {
        // If bcrypt also fails, password is invalid
        valid = false;
      }
    }
    
    if (!valid) {
      return res.status(400).json({ error: 'Invalid password' });
    }

    // Set session
    req.session.user = { 
      uid: user.uid, 
      email: user.email,
      username: user.username,
      name: user.name
    };
    
    res.json({ 
      success: true, 
      message: 'Login successful'
    });
  } catch (err) {
    console.error('Login error:', err);
    res.status(500).json({ error: 'Internal server error' });
  }
});

// Logout
app.get('/api/logout', (req, res) => {
  req.session.destroy(err => {
    if (err) {
      console.error(err);
      return res.status(500).json({ error: 'Logout failed' });
    }
    res.clearCookie('connect.sid');
    res.redirect('/');
  });
});

// Use watchlist routes (protected)
app.use('/api/watchlist', watchlistRoutes);

// Login pages
app.get('/login-username', (req, res) => {
  if (req.session.user) {
    return res.redirect('/update');
  }
  res.sendFile(path.join(__dirname, 'frontend', 'login-username.html'));
});

app.get('/login-email', (req, res) => {
  if (req.session.user) {
    return res.redirect('/update');
  }
  res.sendFile(path.join(__dirname, 'frontend', 'login-email.html'));
});

// Backward compatibility - redirect /login to username login
app.get('/login', (req, res) => {
  res.redirect('/login-username');
});

// Protected route - watchlist dashboard
app.get('/update', requireLogin, (req, res) => {
  res.sendFile(path.join(__dirname, 'protected', 'index2.html'));
});

// Health check endpoint
app.get('/api/health', async (req, res) => {
  try {
    const result = await pool.query('SELECT NOW()');
    res.json({ 
      status: 'OK', 
      database: 'stock_simulation_final',
      timestamp: result.rows[0].now 
    });
  } catch (err) {
    res.status(500).json({ status: 'ERROR', error: err.message });
  }
});

app.listen(port, () => {
  console.log(`Server running at http://localhost:${port}`);
  console.log(`Database: stock_simulation_final`);
  console.log(`Login options:`);
  console.log(`  - http://localhost:${port}/login-username`);
  console.log(`  - http://localhost:${port}/login-email`);
});