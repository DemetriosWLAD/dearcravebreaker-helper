#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
DearCraveBreaker Telegram Bot - Railway Optimized Entry Point
Updated for @dearcravebreaker_helper_bot
"""

import asyncio
import logging
import os
import threading
import time
from flask import Flask, jsonify

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Create Flask app for health checks
app = Flask(__name__)

# Global variables
bot_instance = None

@app.route('/')
def health_check():
    """Health check endpoint for Railway"""
    token_configured = bool(os.getenv('PRODUCTION_TELEGRAM_BOT_TOKEN'))
    return {
        'status': 'healthy',
        'service': 'DearCraveBreaker Bot',
        'platform': 'Railway',
        'version': '2.0',
        'timestamp': time.time(),
        'bot_token_configured': token_configured,
        'bot_running': bot_instance is not None,
        'bot_username': '@dearcravebreaker_helper_bot',
        'features': [
            'No gamification',
            '100 coaching questions',
            'Daily motivation',
            'Breathing exercises',
            'Progress tracking'
        ]
    }

@app.route('/ping')
def ping():
    return "pong"

@app.route('/status')
def status():
    """Detailed status endpoint"""
    token = os.getenv('PRODUCTION_TELEGRAM_BOT_TOKEN')
    return {
        'service': 'DearCraveBreaker Bot',
        'bot_configured': bool(token),
        'bot_token_preview': f"...{token[-10:]}" if token else None,
        'expected_bot': '@dearcravebreaker_helper_bot',
        'bot_instance_active': bot_instance is not None
    }

async def run_bot_with_error_handling():
    """Run bot with enhanced error handling"""
    global bot_instance
    
    try:
        # Check for production token first and set it as main token
        production_token = os.getenv('PRODUCTION_TELEGRAM_BOT_TOKEN')
        if production_token:
            os.environ['TELEGRAM_BOT_TOKEN'] = production_token
            logger.info("Using PRODUCTION_TELEGRAM_BOT_TOKEN as main token")
        
        # Ensure we use the correct token from environment
        telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
        if not telegram_token:
            logger.error("TELEGRAM_BOT_TOKEN is not configured!")
            return
            
        # Import and initialize bot
        from simple_bot import SimpleDearCraveBreakerBot
        bot_instance = SimpleDearCraveBreakerBot()
        
        # Check if bot token is configured
        if not bot_instance.bot_token:
            logger.error("Bot token not configured in bot instance!")
            return
        
        logger.info("Starting DearCraveBreaker Telegram Bot for Railway...")
        
        # Initialize database
        await bot_instance.init_db()
        
        # Clear any existing webhooks before starting
        await bot_instance.delete_webhook()
        await asyncio.sleep(3)
        
        # Start bot polling with retry logic
        retry_count = 0
        max_retries = 5
        
        while retry_count < max_retries:
            try:
                logger.info(f"Starting bot polling (attempt {retry_count + 1}/{max_retries})")
                await bot_instance.run_bot()
                break
            except Exception as e:
                retry_count += 1
                if "409" in str(e) or "Conflict" in str(e):
                    logger.warning(f"409 Conflict on attempt {retry_count}, clearing webhook and retrying...")
                    await bot_instance.delete_webhook()
                    await asyncio.sleep(5 * retry_count)  # Exponential backoff
                else:
                    logger.error(f"Bot error on attempt {retry_count}: {e}")
                    if retry_count >= max_retries:
                        logger.error("Max retries reached, stopping bot")
                        break
                    await asyncio.sleep(10)
        
    except Exception as e:
        logger.error(f"Critical bot error: {e}")
        import traceback
        logger.error(traceback.format_exc())

def start_telegram_bot():
    """Start telegram bot in background"""
    try:
        token = os.getenv('PRODUCTION_TELEGRAM_BOT_TOKEN')
        if not token:
            logger.warning("No PRODUCTION_TELEGRAM_BOT_TOKEN found - bot will not start")
            logger.warning("Please set PRODUCTION_TELEGRAM_BOT_TOKEN with your bot token")
            return
            
        logger.info(f"Starting DearCraveBreaker bot with token: ...{token[-10:] if token else 'None'}")
        
        # Run bot with error handling
        asyncio.run(run_bot_with_error_handling())
        
    except Exception as e:
        logger.error(f"Telegram bot startup error: {e}")
        import traceback
        logger.error(traceback.format_exc())

if __name__ == "__main__":
    # Get port from Railway
    port = int(os.getenv('PORT', 5000))
    
    logger.info(f"Starting DearCraveBreaker on Railway, port {port}")
    
    # Start bot in background thread
    bot_thread = threading.Thread(target=start_telegram_bot, daemon=True)
    bot_thread.start()
    
    # Start Flask server for health checks
    app.run(host='0.0.0.0', port=port, debug=False, threaded=True)