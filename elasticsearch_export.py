#!/usr/bin/env python3
"""
Elasticsearch Export Script
Connects to Elasticsearch, exports data to CSV, and sends via email.
"""

import os
import sys
import csv
import logging
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
import smtplib

try:
    from elasticsearch import Elasticsearch
except ImportError:
    print("Error: elasticsearch package not installed. Run: pip install elasticsearch")
    sys.exit(1)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/var/log/elasticsearch_export.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class ElasticsearchExporter:
    """Handles Elasticsearch connection and data export"""

    def __init__(self):
        """Initialize Elasticsearch connection from environment variables"""
        self.es_host = os.getenv('ES_HOST', 'localhost')
        self.es_port = int(os.getenv('ES_PORT', '9200'))
        self.es_user = os.getenv('ES_USER', '')
        self.es_password = os.getenv('ES_PASSWORD', '')
        self.es_use_ssl = os.getenv('ES_USE_SSL', 'false').lower() == 'true'
        self.es_verify_certs = os.getenv('ES_VERIFY_CERTS', 'true').lower() == 'true'
        self.es_index = os.getenv('ES_INDEX', '*')
        self.es_query = os.getenv('ES_QUERY', '{"query": {"match_all": {}}}')

        self.client = None

    def connect(self):
        """Establish connection to Elasticsearch"""
        try:
            es_config = {
                'hosts': [f"{self.es_host}:{self.es_port}"],
                'verify_certs': self.es_verify_certs,
            }

            if self.es_use_ssl:
                es_config['scheme'] = 'https'

            if self.es_user and self.es_password:
                es_config['basic_auth'] = (self.es_user, self.es_password)

            self.client = Elasticsearch(**es_config)

            # Test connection
            if not self.client.ping():
                raise Exception("Failed to ping Elasticsearch")

            logger.info(f"Successfully connected to Elasticsearch at {self.es_host}:{self.es_port}")
            return True

        except Exception as e:
            logger.error(f"Failed to connect to Elasticsearch: {e}")
            return False

    def export_to_csv(self, output_file):
        """Export data from Elasticsearch to CSV file"""
        try:
            import json

            # Parse query from environment variable
            query_body = json.loads(self.es_query)

            logger.info(f"Searching index: {self.es_index}")
            logger.info(f"Query: {query_body}")

            # Perform search with scroll API for large datasets
            page_size = int(os.getenv('ES_PAGE_SIZE', '1000'))
            scroll_timeout = os.getenv('ES_SCROLL_TIMEOUT', '2m')

            response = self.client.search(
                index=self.es_index,
                body=query_body,
                scroll=scroll_timeout,
                size=page_size
            )

            scroll_id = response['_scroll_id']
            hits = response['hits']['hits']
            total_hits = response['hits']['total']

            # Get total count (handle different ES versions)
            if isinstance(total_hits, dict):
                total_count = total_hits['value']
            else:
                total_count = total_hits

            logger.info(f"Found {total_count} documents")

            if not hits:
                logger.warning("No data found to export")
                return False

            # Collect all field names from first batch
            all_fields = set()
            for hit in hits:
                all_fields.update(hit['_source'].keys())

            # Add metadata fields
            fieldnames = ['_index', '_id', '_score'] + sorted(list(all_fields))

            # Write to CSV
            with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames, extrasaction='ignore')
                writer.writeheader()

                # Write first batch
                for hit in hits:
                    row = {
                        '_index': hit['_index'],
                        '_id': hit['_id'],
                        '_score': hit.get('_score', '')
                    }
                    row.update(hit['_source'])
                    writer.writerow(row)

                # Continue scrolling for remaining data
                while hits:
                    response = self.client.scroll(
                        scroll_id=scroll_id,
                        scroll=scroll_timeout
                    )
                    scroll_id = response['_scroll_id']
                    hits = response['hits']['hits']

                    for hit in hits:
                        row = {
                            '_index': hit['_index'],
                            '_id': hit['_id'],
                            '_score': hit.get('_score', '')
                        }
                        row.update(hit['_source'])
                        writer.writerow(row)

            # Clear scroll
            self.client.clear_scroll(scroll_id=scroll_id)

            logger.info(f"Successfully exported data to {output_file}")
            return True

        except Exception as e:
            logger.error(f"Failed to export data: {e}")
            return False

    def close(self):
        """Close Elasticsearch connection"""
        if self.client:
            self.client.close()
            logger.info("Elasticsearch connection closed")


class EmailSender:
    """Handles email sending with attachments"""

    def __init__(self):
        """Initialize email configuration from environment variables"""
        self.smtp_host = os.getenv('SMTP_HOST', 'localhost')
        self.smtp_port = int(os.getenv('SMTP_PORT', '587'))
        self.smtp_user = os.getenv('SMTP_USER', '')
        self.smtp_password = os.getenv('SMTP_PASSWORD', '')
        self.smtp_use_tls = os.getenv('SMTP_USE_TLS', 'true').lower() == 'true'

        self.from_email = os.getenv('EMAIL_FROM', '')
        self.to_emails = os.getenv('EMAIL_TO', '').split(',')
        self.email_subject = os.getenv('EMAIL_SUBJECT', 'Elasticsearch Export - {date}')
        self.email_body = os.getenv('EMAIL_BODY',
            'Please find attached the Elasticsearch export for {date}.\n\nThis is an automated message.')

    def send_email(self, attachment_path):
        """Send email with CSV attachment"""
        try:
            # Format subject and body with current date
            current_date = datetime.now().strftime('%Y-%m-%d')
            subject = self.email_subject.format(date=current_date)
            body = self.email_body.format(date=current_date)

            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.from_email
            msg['To'] = ', '.join(self.to_emails)
            msg['Subject'] = subject

            # Add body
            msg.attach(MIMEText(body, 'plain'))

            # Add attachment
            if os.path.exists(attachment_path):
                filename = os.path.basename(attachment_path)
                with open(attachment_path, 'rb') as f:
                    part = MIMEBase('application', 'octet-stream')
                    part.set_payload(f.read())
                    encoders.encode_base64(part)
                    part.add_header('Content-Disposition', f'attachment; filename={filename}')
                    msg.attach(part)

                logger.info(f"Attached file: {filename}")
            else:
                logger.error(f"Attachment file not found: {attachment_path}")
                return False

            # Connect and send
            logger.info(f"Connecting to SMTP server {self.smtp_host}:{self.smtp_port}")

            if self.smtp_use_tls:
                server = smtplib.SMTP(self.smtp_host, self.smtp_port)
                server.starttls()
            else:
                server = smtplib.SMTP(self.smtp_host, self.smtp_port)

            if self.smtp_user and self.smtp_password:
                server.login(self.smtp_user, self.smtp_password)

            server.send_message(msg)
            server.quit()

            logger.info(f"Email sent successfully to {', '.join(self.to_emails)}")
            return True

        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False


def main():
    """Main execution function"""
    logger.info("=" * 60)
    logger.info("Starting Elasticsearch Export Script")
    logger.info("=" * 60)

    # Generate output filename with timestamp
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_dir = os.getenv('OUTPUT_DIR', '/tmp')
    output_file = os.path.join(output_dir, f'elasticsearch_export_{timestamp}.csv')

    success = False

    try:
        # Export from Elasticsearch
        exporter = ElasticsearchExporter()
        if exporter.connect():
            if exporter.export_to_csv(output_file):
                exporter.close()

                # Send email
                sender = EmailSender()
                if sender.send_email(output_file):
                    success = True
                    logger.info("Export and email process completed successfully")
                else:
                    logger.error("Export succeeded but email failed")
            else:
                logger.error("Export failed")
                exporter.close()
        else:
            logger.error("Failed to connect to Elasticsearch")

    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        import traceback
        logger.error(traceback.format_exc())

    finally:
        # Cleanup: optionally delete the CSV file after sending
        if success and os.getenv('DELETE_AFTER_SEND', 'false').lower() == 'true':
            try:
                os.remove(output_file)
                logger.info(f"Deleted temporary file: {output_file}")
            except Exception as e:
                logger.warning(f"Failed to delete file {output_file}: {e}")

    logger.info("=" * 60)
    logger.info("Script execution finished")
    logger.info("=" * 60)

    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
