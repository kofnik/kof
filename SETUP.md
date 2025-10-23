# Elasticsearch Export Script - Setup Guide

This script automatically exports data from Elasticsearch to CSV and sends it via email.

## Prerequisites

- Ubuntu/Debian Linux
- Python 3.6 or higher
- Access to an Elasticsearch instance
- SMTP server access for sending emails

## Installation Steps

### 1. Install Python and pip (if not already installed)

```bash
sudo apt-get update
sudo apt-get install python3 python3-pip -y
```

### 2. Install Required Python Packages

```bash
cd /home/user/kof
pip3 install -r requirements.txt
```

Or install packages individually:

```bash
pip3 install elasticsearch python-dotenv
```

### 3. Configure the Script

Copy the example configuration file and edit it with your settings:

```bash
cp .env.example .env
nano .env
```

Edit the following settings in the `.env` file:

#### Elasticsearch Settings:
- `ES_HOST`: Your Elasticsearch host (e.g., localhost or elasticsearch.example.com)
- `ES_PORT`: Port number (default: 9200)
- `ES_USER`: Elasticsearch username (if authentication is enabled)
- `ES_PASSWORD`: Elasticsearch password
- `ES_USE_SSL`: Set to `true` if using HTTPS
- `ES_INDEX`: The index pattern to export (e.g., `logstash-*` or `my-index`)
- `ES_QUERY`: The query in JSON format (default exports all documents)

#### SMTP Settings:
- `SMTP_HOST`: Your SMTP server (e.g., smtp.gmail.com)
- `SMTP_PORT`: SMTP port (587 for TLS, 465 for SSL, 25 for no encryption)
- `SMTP_USER`: Your email username
- `SMTP_PASSWORD`: Your email password or app-specific password
- `SMTP_USE_TLS`: Set to `true` for TLS encryption (recommended)

#### Email Settings:
- `EMAIL_FROM`: Sender email address
- `EMAIL_TO`: Recipient email addresses (comma-separated for multiple recipients)
- `EMAIL_SUBJECT`: Email subject line (use {date} for current date)
- `EMAIL_BODY`: Email message body

#### Output Settings:
- `OUTPUT_DIR`: Directory to store CSV files temporarily (default: /tmp)
- `DELETE_AFTER_SEND`: Set to `true` to delete CSV after sending

### 4. Set Up Log File (Optional but Recommended)

Create a dedicated log file with proper permissions:

```bash
sudo touch /var/log/elasticsearch_export.log
sudo chmod 666 /var/log/elasticsearch_export.log
```

Or the script will automatically create a log file in the script directory if it cannot access /var/log.

### 5. Test the Script

Run the script manually to ensure it works:

```bash
cd /home/user/kof
./run_export.sh
```

Check the log file for any errors:

```bash
tail -f /var/log/elasticsearch_export.log
```

## Setting Up Daily Cron Job

### Method 1: Using crontab (Recommended)

1. Open your crontab editor:

```bash
crontab -e
```

2. Add one of the following lines based on when you want the export to run:

**Run daily at 2:00 AM:**
```
0 2 * * * /home/user/kof/run_export.sh
```

**Run daily at 6:00 AM:**
```
0 6 * * * /home/user/kof/run_export.sh
```

**Run daily at midnight:**
```
0 0 * * * /home/user/kof/run_export.sh
```

**Run every day at 9:00 AM on weekdays only:**
```
0 9 * * 1-5 /home/user/kof/run_export.sh
```

3. Save and exit the editor (Ctrl+X, then Y, then Enter in nano)

4. Verify the cron job is installed:

```bash
crontab -l
```

### Method 2: Using System-wide Cron

Create a file in `/etc/cron.d/`:

```bash
sudo nano /etc/cron.d/elasticsearch-export
```

Add the following content (adjust the time as needed):

```
# Run Elasticsearch export daily at 2:00 AM
0 2 * * * root /home/user/kof/run_export.sh
```

Save and exit. The cron daemon will automatically pick up the new file.

## Cron Schedule Format

```
* * * * * command
│ │ │ │ │
│ │ │ │ └─── Day of week (0-7, Sunday is 0 or 7)
│ │ │ └───── Month (1-12)
│ │ └─────── Day of month (1-31)
│ └───────── Hour (0-23)
└─────────── Minute (0-59)
```

## Troubleshooting

### Script doesn't run via cron

1. Check cron service is running:
```bash
sudo systemctl status cron
```

2. Check cron logs:
```bash
grep CRON /var/log/syslog
```

3. Ensure the script has execute permissions:
```bash
chmod +x /home/user/kof/run_export.sh
chmod +x /home/user/kof/elasticsearch_export.py
```

### Connection errors to Elasticsearch

- Verify Elasticsearch is running and accessible
- Check firewall rules
- Verify credentials in `.env` file
- Test connection manually:
```bash
curl -u username:password http://your-es-host:9200
```

### Email sending fails

**For Gmail:**
- Enable "Less secure app access" or use an App Password
- Generate App Password at: https://myaccount.google.com/apppasswords

**For other providers:**
- Verify SMTP settings (host, port, TLS)
- Check if your IP is not blocked
- Verify credentials

### Permission issues

If you get permission errors:

```bash
# Make scripts executable
chmod +x /home/user/kof/*.sh
chmod +x /home/user/kof/*.py

# Fix log file permissions
sudo chmod 666 /var/log/elasticsearch_export.log
```

### Python packages not found

Ensure packages are installed for the correct Python version:

```bash
python3 -m pip install elasticsearch python-dotenv
```

Or use a virtual environment:

```bash
cd /home/user/kof
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

If using a virtual environment, update `run_export.sh` to activate it first.

## Advanced Configuration

### Custom Query Examples

Export data from the last 24 hours:
```json
ES_QUERY={"query": {"range": {"@timestamp": {"gte": "now-24h"}}}}
```

Export specific fields only:
```json
ES_QUERY={"query": {"match_all": {}}, "_source": ["field1", "field2", "field3"]}
```

Export with filters:
```json
ES_QUERY={"query": {"bool": {"must": [{"match": {"status": "error"}}], "filter": [{"range": {"@timestamp": {"gte": "now-1d"}}}]}}}
```

### Using Multiple Configurations

You can create multiple configuration files and wrapper scripts for different export tasks:

```bash
cp .env .env.production
cp .env .env.errors
# Edit each file with different queries/indexes

# Create separate wrapper scripts that load different .env files
```

## Monitoring

To monitor exports, check the log file:

```bash
# View recent logs
tail -50 /var/log/elasticsearch_export.log

# Watch logs in real-time
tail -f /var/log/elasticsearch_export.log

# Search for errors
grep ERROR /var/log/elasticsearch_export.log
```

## Security Best Practices

1. Protect your `.env` file:
```bash
chmod 600 .env
```

2. Never commit `.env` to version control (it's ignored by default)

3. Use app-specific passwords for email instead of your main password

4. Consider using Elasticsearch API keys instead of user/password authentication

5. Restrict access to the script directory:
```bash
chmod 700 /home/user/kof
```

## Uninstalling

To remove the cron job:

```bash
crontab -e
# Delete the line containing run_export.sh
```

Or remove system-wide cron:
```bash
sudo rm /etc/cron.d/elasticsearch-export
```

To remove the script:
```bash
rm -rf /home/user/kof
sudo rm /var/log/elasticsearch_export.log
```
