# Elasticsearch Daily Export Script

Automated script for exporting data from Elasticsearch to CSV and sending via email on a daily schedule.

## Overview

This project provides a complete solution for:
- Connecting to Elasticsearch databases
- Exporting query results to CSV format
- Sending CSV files via email
- Running automatically on a daily schedule using cron

## Features

- **Flexible Querying**: Support for custom Elasticsearch queries in JSON format
- **Large Dataset Handling**: Uses Elasticsearch scroll API for efficient export of large datasets
- **Email Delivery**: Automatic email sending with CSV attachment
- **Configurable**: All settings managed through environment variables
- **Logging**: Comprehensive logging for monitoring and debugging
- **Error Handling**: Robust error handling and reporting
- **Secure**: Supports SSL/TLS for Elasticsearch and SMTP connections

## Quick Start

1. **Install dependencies:**
   ```bash
   pip3 install -r requirements.txt
   ```

2. **Configure settings:**
   ```bash
   cp .env.example .env
   nano .env  # Edit with your settings
   ```

3. **Test the script:**
   ```bash
   ./run_export.sh
   ```

4. **Set up daily cron job:**
   ```bash
   crontab -e
   # Add: 0 2 * * * /home/user/kof/run_export.sh
   ```

## Files

- `elasticsearch_export.py` - Main Python script for export and email
- `run_export.sh` - Wrapper script for cron execution
- `.env.example` - Example configuration file
- `requirements.txt` - Python package dependencies
- `SETUP.md` - Detailed setup and configuration guide

## Configuration

All configuration is done through the `.env` file:

### Elasticsearch
- Connection settings (host, port, credentials)
- Index pattern to export
- Custom query in JSON format
- SSL/TLS options

### Email
- SMTP server settings
- Sender and recipient addresses
- Email subject and body templates

### Output
- CSV output directory
- File retention settings

See [SETUP.md](SETUP.md) for detailed configuration instructions.

## Usage

### Manual Execution
```bash
./run_export.sh
```

### Automated Daily Execution
Set up a cron job to run at your preferred time:
```bash
# Daily at 2:00 AM
0 2 * * * /home/user/kof/run_export.sh

# Daily at 6:00 AM
0 6 * * * /home/user/kof/run_export.sh

# Weekdays at 9:00 AM
0 9 * * 1-5 /home/user/kof/run_export.sh
```

## Requirements

- Ubuntu/Debian Linux
- Python 3.6+
- Elasticsearch access
- SMTP server access

## Logging

Logs are written to `/var/log/elasticsearch_export.log` by default.

View logs:
```bash
tail -f /var/log/elasticsearch_export.log
```

## Troubleshooting

For common issues and solutions, see the [SETUP.md](SETUP.md) file.

## Security Notes

- Keep your `.env` file secure and never commit it to version control
- Use app-specific passwords for email accounts
- Consider using Elasticsearch API keys instead of username/password
- Restrict file permissions appropriately

## License

This project is provided as-is for use in your environment.

## Support

For detailed setup instructions, advanced configuration, and troubleshooting, see [SETUP.md](SETUP.md).
