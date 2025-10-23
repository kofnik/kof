#!/bin/bash

# Elasticsearch Export Runner Script
# This script is designed to be run by cron

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Configuration file path
ENV_FILE="${SCRIPT_DIR}/.env"

# Check if .env file exists
if [ ! -f "$ENV_FILE" ]; then
    echo "ERROR: Configuration file not found: $ENV_FILE"
    echo "Please copy .env.example to .env and configure it."
    exit 1
fi

# Load environment variables from .env file
set -a
source "$ENV_FILE"
set +a

# Ensure log directory exists
LOG_DIR="/var/log"
LOG_FILE="${LOG_DIR}/elasticsearch_export.log"

# Create log file if it doesn't exist (needs sudo or proper permissions)
if [ ! -f "$LOG_FILE" ]; then
    touch "$LOG_FILE" 2>/dev/null || {
        echo "WARNING: Cannot create log file at $LOG_FILE"
        echo "Using alternate location: ${SCRIPT_DIR}/elasticsearch_export.log"
        LOG_FILE="${SCRIPT_DIR}/elasticsearch_export.log"
        touch "$LOG_FILE"
    }
fi

# Make log file writable
chmod 644 "$LOG_FILE" 2>/dev/null || true

# Run the Python script
cd "$SCRIPT_DIR"

# Try to use Python 3
if command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
elif command -v python &> /dev/null; then
    PYTHON_CMD="python"
else
    echo "ERROR: Python is not installed" | tee -a "$LOG_FILE"
    exit 1
fi

# Check if required packages are installed
$PYTHON_CMD -c "import elasticsearch" 2>/dev/null || {
    echo "ERROR: elasticsearch package not installed" | tee -a "$LOG_FILE"
    echo "Please run: pip install -r requirements.txt" | tee -a "$LOG_FILE"
    exit 1
}

# Execute the export script
echo "Starting Elasticsearch export at $(date)" >> "$LOG_FILE"
$PYTHON_CMD "${SCRIPT_DIR}/elasticsearch_export.py"
EXIT_CODE=$?

if [ $EXIT_CODE -eq 0 ]; then
    echo "Export completed successfully at $(date)" >> "$LOG_FILE"
else
    echo "Export failed with exit code $EXIT_CODE at $(date)" >> "$LOG_FILE"
fi

exit $EXIT_CODE
