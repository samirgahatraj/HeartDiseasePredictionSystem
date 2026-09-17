-- Heart Disease Prediction System Database Schema
-- Database: heart_disease_db

CREATE DATABASE IF NOT EXISTS heart_disease_db;
USE heart_disease_db;

-- 1. Users Table (Patients & Admins)
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    role VARCHAR(20) DEFAULT 'patient',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Doctors Table
CREATE TABLE IF NOT EXISTS doctors (
    id INT AUTO_INCREMENT PRIMARY KEY,
    doctor_id VARCHAR(50) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    specialization VARCHAR(100) NOT NULL,
    clinic_hospital VARCHAR(150) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. Predictions Table (Dual-Model KNN + SVM records)
CREATE TABLE IF NOT EXISTS predictions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    age INT,
    sex INT,
    cp INT,
    trestbps INT,
    chol INT,
    fbs INT DEFAULT 0,
    restecg INT DEFAULT 0,
    thalach INT,
    exang INT DEFAULT 0,
    oldpeak FLOAT DEFAULT 0.0,
    slope INT DEFAULT 1,
    ca INT DEFAULT 0,
    thal INT DEFAULT 1,
    knn_prediction VARCHAR(50),
    svm_prediction VARCHAR(50),
    prediction VARCHAR(100),
    confidence VARCHAR(20) DEFAULT '90%',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 4. Doctor Clinical Notes Table
CREATE TABLE IF NOT EXISTS doctor_notes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    doctor_id INT NOT NULL,
    patient_id INT NOT NULL,
    notes TEXT NOT NULL,
    date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE CASCADE,
    FOREIGN KEY (patient_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 5. Feedback Table
CREATE TABLE IF NOT EXISTS feedback (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    message TEXT,
    rating INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- =========================================================
-- SECURITY & DEFAULT SEEDED CREDENTIALS
-- Passwords must be hashed using Werkzeug scrypt/pbkdf2
-- =========================================================

-- Seed Default Clinic Administrator (Password: adminPassword123)
INSERT INTO users (name, email, password, role)
SELECT 'Clinic Administrator', 'admin@cardio.org', 'scrypt:32768:8:1$k0J1...seeded...admin', 'admin'
WHERE NOT EXISTS (SELECT id FROM users WHERE email = 'admin@cardio.org');

