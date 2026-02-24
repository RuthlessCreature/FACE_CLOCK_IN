CREATE DATABASE IF NOT EXISTS faceclock CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE faceclock;

CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  employee_id VARCHAR(50) NOT NULL UNIQUE,
  face_embedding BLOB NULL,
  role ENUM('ADMIN','OPERATOR','USER') NOT NULL DEFAULT 'USER',
  status ENUM('ACTIVE','INACTIVE') NOT NULL DEFAULT 'ACTIVE',
  hashed_password VARCHAR(255) NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NULL DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP,
  KEY ix_users_employee_id (employee_id)
);

CREATE TABLE IF NOT EXISTS stations (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  camera_url VARCHAR(255) NOT NULL,
  status ENUM('NORMAL','LOCKED','OFFLINE') NOT NULL DEFAULT 'OFFLINE',
  last_checkin_time DATETIME NULL,
  last_seen_time DATETIME NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NULL DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP,
  KEY ix_stations_status (status)
);

CREATE TABLE IF NOT EXISTS checkin_logs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  station_id INT NOT NULL,
  timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  similarity FLOAT NOT NULL,
  snapshot_path VARCHAR(255) NULL,
  KEY ix_checkin_user_station_time (user_id, station_id, timestamp),
  CONSTRAINT fk_checkin_user FOREIGN KEY (user_id) REFERENCES users(id),
  CONSTRAINT fk_checkin_station FOREIGN KEY (station_id) REFERENCES stations(id)
);

CREATE TABLE IF NOT EXISTS alerts (
  id INT AUTO_INCREMENT PRIMARY KEY,
  station_id INT NOT NULL,
  type VARCHAR(50) NOT NULL,
  trigger_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  resolved BOOLEAN NOT NULL DEFAULT FALSE,
  resolved_time DATETIME NULL,
  KEY ix_alert_station_time (station_id, trigger_time),
  CONSTRAINT fk_alert_station FOREIGN KEY (station_id) REFERENCES stations(id)
);

CREATE TABLE IF NOT EXISTS rule_configs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  checkin_interval_minutes INT NOT NULL DEFAULT 120,
  lock_timeout_seconds INT NOT NULL DEFAULT 240,
  similarity_threshold FLOAT NOT NULL DEFAULT 0.4,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  updated_by INT NULL,
  CONSTRAINT fk_rule_updater FOREIGN KEY (updated_by) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS storage_configs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  video_storage_path VARCHAR(255) NOT NULL,
  video_retention_days INT NOT NULL DEFAULT 90,
  segment_seconds INT NOT NULL DEFAULT 3600,
  snapshot_enabled BOOLEAN NOT NULL DEFAULT TRUE,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
