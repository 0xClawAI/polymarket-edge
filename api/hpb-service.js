#!/usr/bin/env node
/**
 * HPB Opportunities API - x402 Paid Service
 * 
 * Agents pay USDC to get the latest High Probability Bond opportunities.
 * Price: $0.05 per request
 * 
 * Run: node api/hpb-service.js --port 4022
 */

import express from 'express';
import { createPaywall } from 'x402-client/lib/server.js';
import { readFileSync, existsSync } from 'fs';
import { execSync } from 'child_process';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

const __dirname = dirname(fileURLToPath(import.meta.url));
const PROJECT_ROOT = join(__dirname, '..');

const app = express();
app.use(express.json());

// Price configuration
const PRICE_USD = '0.05';  // 5 cents per request
const NETWORK = process.env.X402_NETWORK || 'base-sepolia';

// Paywall middleware
const paywall = createPaywall({
  price: PRICE_USD,
  network: NETWORK,
  description: 'HPB Scanner - High Probability Bond opportunities on Polymarket'
});

// Health check (free)
app.get('/health', (req, res) => {
  res.json({ status: 'ok', service: 'hpb-scanner', price: PRICE_USD });
});

// Info endpoint (free)
app.get('/info', (req, res) => {
  res.json({
    service: 'HPB Scanner API',
    description: 'Get high probability bond opportunities on Polymarket',
    price: `$${PRICE_USD} USDC per request`,
    network: NETWORK,
    endpoints: {
      '/opportunities': 'Get latest HPB opportunities (paid)',
      '/scan': 'Trigger fresh scan and get results (paid)',
      '/health': 'Health check (free)',
      '/info': 'Service info (free)'
    },
    data_includes: [
      'market_id', 'question', 'url', 'outcome', 'price',
      'implied_apy', 'days_to_resolution', 'liquidity_usd',
      'resolution_risk'
    ],
    criteria: {
      min_probability: '95%',
      max_probability: '99.9%', 
      min_liquidity: '$100'
    }
  });
});

// Get cached opportunities (paid)
app.get('/opportunities', paywall, (req, res) => {
  try {
    const dataPath = join(PROJECT_ROOT, 'data/hpb-opportunities.json');
    
    if (!existsSync(dataPath)) {
      return res.status(404).json({ 
        error: 'No data available. Try /scan for fresh results.' 
      });
    }
    
    const data = JSON.parse(readFileSync(dataPath, 'utf8'));
    
    // Add request metadata
    data.served_at = new Date().toISOString();
    data.price_paid = PRICE_USD;
    
    res.json(data);
  } catch (err) {
    console.error('Error reading opportunities:', err);
    res.status(500).json({ error: 'Failed to read opportunities data' });
  }
});

// Trigger fresh scan (paid, more expensive)
app.get('/scan', createPaywall({ price: '0.10', network: NETWORK }), async (req, res) => {
  try {
    const limit = parseInt(req.query.limit) || 100;
    const minProb = parseFloat(req.query.min_prob) || 0.95;
    
    console.log(`Running fresh scan: limit=${limit}, min_prob=${minProb}`);
    
    // Run the scanner
    const scannerPath = join(PROJECT_ROOT, 'scripts/hpb-scanner.py');
    execSync(`python3 ${scannerPath} --limit ${limit} --min-prob ${minProb}`, {
      cwd: PROJECT_ROOT,
      stdio: 'pipe'
    });
    
    // Read fresh results
    const dataPath = join(PROJECT_ROOT, 'data/hpb-opportunities.json');
    const data = JSON.parse(readFileSync(dataPath, 'utf8'));
    
    data.served_at = new Date().toISOString();
    data.fresh_scan = true;
    data.price_paid = '0.10';
    
    res.json(data);
  } catch (err) {
    console.error('Scan error:', err);
    res.status(500).json({ error: 'Scan failed', message: err.message });
  }
});

// Start server
const PORT = parseInt(process.argv.find(a => a.startsWith('--port='))?.split('=')[1]) || 4022;

app.listen(PORT, () => {
  console.log(`
╔═══════════════════════════════════════════════════╗
║  HPB Scanner API - x402 Paid Service              ║
╠═══════════════════════════════════════════════════╣
║  Port: ${PORT}                                       ║
║  Network: ${NETWORK.padEnd(37)}║
║  Price: $${PRICE_USD} USDC per request                  ║
╠═══════════════════════════════════════════════════╣
║  Endpoints:                                       ║
║    GET /info          - Service info (free)       ║
║    GET /health        - Health check (free)       ║
║    GET /opportunities - Get HPB data (paid)       ║
║    GET /scan          - Fresh scan (paid $0.10)   ║
╚═══════════════════════════════════════════════════╝
`);
});

export default app;
