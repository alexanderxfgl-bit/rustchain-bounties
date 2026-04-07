# Miner Status Notification System

## Overview

The Miner Status Notification System monitors RustChain miners and automatically sends alerts via Discord, Email, or Twitter/X when miners go offline.

## Features

- **Real-time Monitoring**: Continuously monitors miner status with configurable check intervals
- **Multi-Channel Alerts**: Supports Discord webhooks, Email (SMTP), and Twitter/X
- **Smart Alerting**: Uses configurable thresholds to avoid false positives
- **Recovery Notifications**: Alerts when miners come back online
- **Easy Configuration**: Simple YAML-based configuration
- **Test Mode**: Run single checks for testing without continuous monitoring

## Installation

### Prerequisites

- Python 3.7 or higher
- Pip package manager

### Setup

1. Install the required dependencies:

```bash
pip install -r requirements-monitor.txt
```

2. Run the monitor once to create a sample configuration file:

```bash
python miner_monitor.py --config config.yaml --once
```

This will create a `config.yaml` file with example configuration.

## Configuration

Edit the `config.yaml` file to configure your miners and notification preferences:

```yaml
miners:
  - name: "My Main Miner"
    node_url: "https://50.28.86.131"
    wallet: "your_wallet_address_here"
    timeout: 300  # seconds before considered offline

  - name: "Backup Miner"
    node_url: "https://your-node-url.com"
    wallet: "backup_wallet_address"
    timeout: 300

notifications:
  discord:
    webhook_url: "https://discord.com/api/webhooks/YOUR_WEBHOOK_URL"
    enabled: true
  
  email:
    smtp_server: "smtp.gmail.com"
    smtp_port: 587
    username: "your_email@gmail.com"
    password: "your_app_password"  # Use app password for Gmail
    to_addresses:
      - "alerts@example.com"
    enabled: false
  
  twitter:
    api_key: "your_twitter_api_key"
    api_secret: "your_twitter_api_secret"
    access_token: "your_twitter_access_token"
    access_secret: "your_twitter_access_secret"
    enabled: false

monitoring:
  check_interval: 60  # Check every 60 seconds
  offline_threshold: 3  # Alert after 3 consecutive failures
```

## Usage

### Run in Monitoring Mode

To start continuous monitoring:

```bash
python miner_monitor.py --config config.yaml
```

The monitor will:
- Check each miner's status every 60 seconds (configurable)
- Alert when a miner fails 3 consecutive checks (configurable)
- Alert when a previously offline miner comes back online

### Run Single Check

To test your configuration or run a single status check:

```bash
python miner_monitor.py --config config.yaml --once
```

This will check all miners once and report their status, then exit.

## Setting Up Notification Channels

### Discord

1. Create a Discord server or use an existing one
2. Go to Server Settings → Integrations → Webhooks
3. Create a new webhook
4. Copy the webhook URL and paste it into `config.yaml`
5. Set `enabled: true` for Discord notifications

### Email

1. For Gmail, enable 2-factor authentication
2. Generate an app-specific password in your Google Account settings
3. Use the app password (not your regular password) in the configuration
4. Set `enabled: true` for email notifications

### Twitter/X

Twitter API support is planned but not yet implemented. Currently, the system will log that a Twitter notification would be sent.

## How It Works

1. **Health Checks**: The monitor queries each miner's `/health` endpoint to check if it's responsive
2. **Consecutive Failures**: The system tracks consecutive failures for each miner
3. **Threshold-Based Alerting**: Alerts are sent only when failures exceed the configured threshold (default: 3)
4. **Recovery Detection**: When a previously offline miner responds successfully, a recovery notification is sent
5. **Multi-Channel Dispatch**: Alerts are sent simultaneously through all enabled channels

## Troubleshooting

### Miner Shows Offline but is Running

- Check the `node_url` in your configuration is correct
- Ensure the miner has a `/health` endpoint or modify the health check logic
- Increase the timeout value in the configuration
- Check network connectivity between the monitor and miner

### Discord Notifications Not Sending

- Verify the webhook URL is correct and hasn't expired
- Check the webhook has permission to post in the channel
- Check the monitor logs for error messages

### Email Notifications Not Sending

- For Gmail, use an app-specific password (not your account password)
- Check your email provider's SMTP settings and port
- Ensure your email provider allows SMTP access
- Check the monitor logs for authentication errors

## Running as a Service

### Using systemd (Linux)

Create a systemd service file `/etc/systemd/system/rustchain-miner-monitor.service`:

```ini
[Unit]
Description=RustChain Miner Status Monitor
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/path/to/rustchain-bounties
ExecStart=/usr/bin/python3 miner_monitor.py --config config.yaml
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start the service:

```bash
sudo systemctl enable rustchain-miner-monitor
sudo systemctl start rustchain-miner-monitor
```

### Using nohup (Simple background run)

```bash
nohup python miner_monitor.py --config config.yaml > miner-monitor.log 2>&1 &
```

## Advanced Configuration

### Custom Health Check Endpoints

If your miners use a different endpoint for health checks, modify the `check_miner_status()` method in `miner_monitor.py`:

```python
def check_miner_status(self, miner: Dict) -> bool:
    try:
        # Customize this based on your miner's API
        health_url = f"{miner['node_url']}/custom/health"
        # ... rest of the implementation
```

### Multiple Notification Channels

You can enable multiple notification channels simultaneously. All enabled channels will receive alerts:

```yaml
notifications:
  discord:
    enabled: true
  email:
    enabled: true
  twitter:
    enabled: false  # Enable when available
```

## Security Considerations

- Never commit `config.yaml` with real credentials to version control
- Use app-specific passwords for email services
- Protect Discord webhook URLs
- Consider using environment variables for sensitive configuration
- Rotate credentials periodically

## Contributing

To improve the miner monitoring system:

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Make your changes and test thoroughly
4. Submit a pull request with a clear description

## Support

For issues or questions:
- Open an issue on GitHub
- Check existing issues for similar problems
- Review the logs for error messages

## License

This project is part of RustChain and follows the same license.