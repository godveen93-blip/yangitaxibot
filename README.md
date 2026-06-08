# Telegram Taxi Bot

Telegram bot for taxi ride sharing with AI-powered location parsing.

## Features

- AI-powered location detection from group chat names
- Automatic order management
- Spam prevention
- Admin controls
- Persistent database storage

## Deploy to Render

### Quick Setup:

1. **Push code to GitHub** (if not already done):
   ```bash
   git add .
   git commit -m "Add Render configuration"
   git push origin main
   ```

2. **Create service on Render:**
   - Go to [render.com](https://render.com) and sign in
   - Click "New +" → "Web Service"
   - Connect your GitHub repository
   - Render will automatically detect `render.yaml`

3. **Configure Environment Variables** in Render dashboard:
   - `TELEGRAM_BOT_TOKEN` - Get from [@BotFather](https://t.me/BotFather)
   - `ADMIN_IDS` - Your Telegram user ID(s), comma-separated (e.g., `123456789`)

4. **Deploy:**
   - Click "Create Web Service"
   - Monitor logs in Render dashboard

## Local Development

```bash
# Install dependencies
pip install -r yangitaxibot/requirements.txt

# Set environment variables
export TELEGRAM_BOT_TOKEN="your_token_here"
export ADMIN_IDS="123456789"

# Run the bot
cd yangitaxibot
python main.py
```

## Project Structure

```
/workspace/
├── render.yaml           # Render deployment configuration
├── .gitignore           # Git ignore rules
├── README.md            # This file
└── yangitaxibot/
    ├── main.py          # Main bot application
    ├── config.py        # Configuration settings
    ├── database.py      # Database operations
    ├── ai_parser.py     # AI location parser
    ├── locations.json   # Location data
    └── requirements.txt # Python dependencies
```

## License

MIT