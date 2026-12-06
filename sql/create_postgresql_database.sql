-- Run as a PostgreSQL administrator. Do not commit a real password to source control.
CREATE USER civicconnect_user WITH PASSWORD 'replace-with-a-strong-password';
CREATE DATABASE civicconnect OWNER civicconnect_user ENCODING 'UTF8';
GRANT ALL PRIVILEGES ON DATABASE civicconnect TO civicconnect_user;
