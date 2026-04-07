#!/usr/bin/env python3
"""
Miner Status Notification System

Monitors RustChain miner status and sends alerts via Discord/Email/X when miners go offline.

Usage:
    python miner_monitor.py --config config.yaml

Configuration:
    Create a config.yaml file with the following structure:

    miners:
      - name: "Miner 1"
        node_url: "https://50.28.86.131"
        wallet: "wallet_address"
        timeout: 300  # seconds before considered offline

    notifications:
      discord:
        webhook_url: "https://discord.com/api/webhooks/..."
        enabled: true
      
      email:
        smtp_server: "smtp.gmail.com"
        smtp_port: 587
        username: "your_email@gmail.com"
        password: "your_password"
        to_addresses:
          - "alert@example.com"
        enabled: false
      
      twitter:
        api_key: "your_api_key"
        api_secret: "your_api_secret"
        access_token: "your_access_token"
        access_secret: "your_access_secret"
        enabled: false

    monitoring:
      check_interval: 60  # seconds
      offline_threshold: 3  # consecutive failures before alerting
"""

import asyncio
import logging
import yaml
import requests
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
import os
import sys
from typing import Dict, List, Optional
import time

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MinerStatusMonitor:
    """Monitor miner status and send notifications when offline"""
    
    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = config_path
        self.config = self.load_config()
        self.miner_status: Dict[str, Dict] = {}
        self.offline_threshold = self.config['monitoring']['offline_threshold']
        
    def load_config(self) -> Dict:
        """Load configuration from YAML file"""
        try:
            with open(self.config_path, 'r') as f:
                config = yaml.safe_load(f)
            logger.info(f"Loaded configuration from {self.config_path}")
            return config
        except FileNotFoundError:
            logger.error(f"Config file not found: {self.config_path}")
            logger.info("Creating example config file...")
            self.create_example_config()
            raise
        except yaml.YAMLError as e:
            logger.error(f"Error parsing config: {e}")
            raise
    
    def create_example_config(self):
        """Create an example configuration file"""
        example_config = {
            'miners': [
                {
                    'name': 'Miner 1',
                    'node_url': 'https://50.28.86.131',
                    'wallet': 'your_wallet_address',
                    'timeout': 300
                }
            ],
            'notifications': {
                'discord': {
                    'webhook_url': 'https://discord.com/api/webhooks/YOUR_WEBHOOK',
                    'enabled': False
                },
                'email': {
                    'smtp_server': 'smtp.gmail.com',
                    'smtp_port': 587,
                    'username': 'your_email@gmail.com',
                    'password': 'your_password_or_app_password',
                    'to_addresses': ['alert@example.com'],
                    'enabled': False
                },
                'twitter': {
                    'api_key': 'your_api_key',
                    'api_secret': 'your_api_secret',
                    'access_token': 'your_access_token',
                    'access_secret': 'your_access_secret',
                    'enabled': False
                }
            },
            'monitoring': {
                'check_interval': 60,
                'offline_threshold': 3
            }
        }
        
        with open('config.yaml', 'w') as f:
            yaml.dump(example_config, f, default_flow_style=False)
        logger.info("Created example config.yaml - please configure it and run again")
    
    def check_miner_status(self, miner: Dict) -> bool:
        """Check if a miner is online by querying its node"""
        try:
            node_url = miner['node_url']
            wallet = miner.get('wallet', '')
            
            # Try to query the node's status endpoint
            # This is a simple health check - adjust based on actual API
            health_url = f"{node_url}/health"
            
            response = requests.get(health_url, timeout=30)
            
            if response.status_code == 200:
                return True
            else:
                logger.warning(f"Miner {miner['name']} returned status {response.status_code}")
                return False
                
        except requests.exceptions.RequestException as e:
            logger.warning(f"Error checking miner {miner['name']}: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error checking miner {miner['name']}: {e}")
            return False
    
    def send_discord_notification(self, miner_name: str, status: str, details: str):
        """Send notification via Discord webhook"""
        try:
            discord_config = self.config['notifications']['discord']
            if not discord_config['enabled']:
                return
            
            webhook_url = discord_config['webhook_url']
            
            # Create Discord message
            if status == 'offline':
                color = 16711680  # Red
                title = f"⚠️ {miner_name} is OFFLINE"
                description = f"Miner {miner_name} has gone offline.\n\n{details}"
            else:
                color = 65280  # Green
                title = f"✅ {miner_name} is back ONLINE"
                description = f"Miner {miner_name} has come back online.\n\n{details}"
            
            payload = {
                "embeds": [{
                    "title": title,
                    "description": description,
                    "color": color,
                    "timestamp": datetime.now().isoformat(),
                    "footer": {"text": "RustChain Miner Monitor"}
                }]
            }
            
            response = requests.post(webhook_url, json=payload)
            if response.status_code == 204:
                logger.info(f"Discord notification sent for {miner_name}")
            else:
                logger.error(f"Failed to send Discord notification: {response.status_code}")
                
        except Exception as e:
            logger.error(f"Error sending Discord notification: {e}")
    
    def send_email_notification(self, miner_name: str, status: str, details: str):
        """Send notification via email"""
        try:
            email_config = self.config['notifications']['email']
            if not email_config['enabled']:
                return
            
            smtp_server = email_config['smtp_server']
            smtp_port = email_config['smtp_port']
            username = email_config['username']
            password = email_config['password']
            to_addresses = email_config['to_addresses']
            
            # Create email
            if status == 'offline':
                subject = f"⚠️ {miner_name} is OFFLINE - RustChain Miner Alert"
                body = f"Miner {miner_name} has gone offline.\n\n{details}"
            else:
                subject = f"✅ {miner_name} is back ONLINE - RustChain Miner Alert"
                body = f"Miner {miner_name} has come back online.\n\n{details}"
            
            msg = MIMEMultipart()
            msg['From'] = username
            msg['To'] = ', '.join(to_addresses)
            msg['Subject'] = subject
            
            msg.attach(MIMEText(body, 'plain'))
            
            # Send email
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()
                server.login(username, password)
                server.send_message(msg)
            
            logger.info(f"Email notification sent for {miner_name}")
            
        except Exception as e:
            logger.error(f"Error sending email notification: {e}")
    
    def send_twitter_notification(self, miner_name: str, status: str, details: str):
        """Send notification via Twitter/X"""
        try:
            twitter_config = self.config['notifications']['twitter']
            if not twitter_config['enabled']:
                return
            
            # Note: This requires tweepy or another Twitter library
            # For now, we'll log that this would send a tweet
            logger.info(f"Twitter notification would be sent for {miner_name} (not yet implemented)")
            
        except Exception as e:
            logger.error(f"Error sending Twitter notification: {e}")
    
    def send_notifications(self, miner_name: str, status: str, details: str):
        """Send notifications via all enabled channels"""
        self.send_discord_notification(miner_name, status, details)
        self.send_email_notification(miner_name, status, details)
        self.send_twitter_notification(miner_name, status, details)
    
    def monitor_miners(self):
        """Monitor all miners and send alerts when they go offline"""
        check_interval = self.config['monitoring']['check_interval']
        
        logger.info(f"Starting miner monitoring (interval: {check_interval}s)")
        
        # Initialize miner status
        for miner in self.config['miners']:
            self.miner_status[miner['name']] = {
                'status': 'unknown',
                'consecutive_failures': 0,
                'last_check': None,
                'first_offline_time': None
            }
        
        while True:
            logger.info("Checking miner status...")
            
            for miner in self.config['miners']:
                miner_name = miner['name']
                current_status = self.check_miner_status(miner)
                miner_info = self.miner_status[miner_name]
                
                if current_status:
                    # Miner is online
                    if miner_info['status'] == 'offline':
                        # Miner came back online
                        duration = datetime.now() - miner_info['first_offline_time']
                        details = f"Was offline for {duration.seconds // 60} minutes"
                        self.send_notifications(miner_name, 'online', details)
                    
                    miner_info['status'] = 'online'
                    miner_info['consecutive_failures'] = 0
                    miner_info['first_offline_time'] = None
                    logger.info(f"Miner {miner_name}: ONLINE")
                    
                else:
                    # Miner is offline
                    miner_info['consecutive_failures'] += 1
                    
                    if miner_info['status'] == 'online':
                        # Just went offline - record first offline time
                        miner_info['first_offline_time'] = datetime.now()
                    
                    if miner_info['consecutive_failures'] >= self.offline_threshold:
                        if miner_info['status'] != 'offline':
                            # First time crossing threshold - send alert
                            duration = timedelta(seconds=miner.get('timeout', 300))
                            details = f"Node: {miner['node_url']}\nWallet: {miner.get('wallet', 'N/A')}"
                            self.send_notifications(miner_name, 'offline', details)
                        
                        miner_info['status'] = 'offline'
                        logger.warning(f"Miner {miner_name}: OFFLINE (failures: {miner_info['consecutive_failures']})")
                    else:
                        logger.info(f"Miner {miner_name}: Temporary issue (failures: {miner_info['consecutive_failures']})")
                
                miner_info['last_check'] = datetime.now()
            
            # Wait before next check
            time.sleep(check_interval)
    
    def run_once(self):
        """Run a single check of all miners (useful for testing)"""
        logger.info("Running single miner status check...")
        
        for miner in self.config['miners']:
            miner_name = miner['name']
            status = self.check_miner_status(miner)
            status_str = "ONLINE" if status else "OFFLINE"
            print(f"Miner {miner_name}: {status_str}")


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='RustChain Miner Status Monitor')
    parser.add_argument('--config', default='config.yaml', help='Path to config file')
    parser.add_argument('--once', action='store_true', help='Run single check and exit')
    
    args = parser.parse_args()
    
    try:
        monitor = MinerStatusMonitor(args.config)
        
        if args.once:
            monitor.run_once()
        else:
            monitor.monitor_miners()
            
    except FileNotFoundError:
        logger.error("Configuration file not found. A sample config.yaml has been created.")
        logger.info("Please configure config.yaml with your miners and notification settings.")
        sys.exit(1)
    except KeyboardInterrupt:
        logger.info("Monitoring stopped by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()