-- Heart Disease Prediction System Production Database Schema
-- Database: heart_disease_db
-- Note: Schema DDL only. Do NOT place demo accounts or default credentials here.
-- Use `backend/seed.py --init-admin` (with SEED_ADMIN_EMAIL / SEED_ADMIN_PASSWORD env vars)
-- to provision the initial administrator, and `--demo` only in non-production environments.

CREATE DATABASE IF NOT EXISTS heart_disease_db;
USE heart_disease_db;

-- 1. Users Table (Patients & Admins)
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'patient',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Doctors Table (Provisioned by Clinic Administrators)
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

-- 3. Doctor-Patient Assignments Table (Enforces scoped clinical access)
CREATE TABLE IF NOT EXISTS doctor_patient_assignments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    doctor_id INT NOT NULL,
    patient_id INT NOT NULL,
    assigned_by INT NULL,
    assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_doctor_patient (doctor_id, patient_id),
    FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE CASCADE,
    FOREIGN KEY (patient_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (assigned_by) REFERENCES users(id) ON DELETE SET NULL
);

-- 4. Predictions Table (Dual-Model KNN + SVM records with calibrated individual probabilities)
CREATE TABLE IF NOT EXISTS predictions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    age INT NOT NULL,
    sex INT NOT NULL,
    cp INT NOT NULL,
    trestbps INT NOT NULL,
    chol INT NOT NULL,
    fbs INT NOT NULL DEFAULT 0,
    restecg INT NOT NULL DEFAULT 0,
    thalach INT NOT NULL,
    exang INT NOT NULL DEFAULT 0,
    oldpeak FLOAT NOT NULL DEFAULT 0.0,
    slope INT NOT NULL DEFAULT 1,
    ca INT NOT NULL DEFAULT 0,
    thal INT NOT NULL DEFAULT 2,
    knn_prediction VARCHAR(50) NOT NULL,
    svm_prediction VARCHAR(50) NOT NULL,
    prediction VARCHAR(100) NOT NULL,
    knn_probability FLOAT NULL,
    svm_probability FLOAT NULL,
    consensus_probability FLOAT NULL,
    confidence VARCHAR(20) NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 5. Doctor Clinical Notes Table
CREATE TABLE IF NOT EXISTS doctor_notes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    doctor_id INT NOT NULL,
    patient_id INT NOT NULL,
    notes TEXT NOT NULL,
    date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (doctor_id) REFERENCES doctors(id) ON DELETE CASCADE,
    FOREIGN KEY (patient_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 6. Feedback Table
CREATE TABLE IF NOT EXISTS feedback (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    message TEXT NOT NULL,
    rating INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
