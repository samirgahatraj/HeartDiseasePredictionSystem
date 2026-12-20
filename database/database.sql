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

-- 4. Predictions Table (Dual-Model KNN + SVM records with calibrated probabilities)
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

-- =========================================================
-- DEFAULT SEEDED DEMO ACCOUNTS (Werkzeug scrypt hashes)
-- =========================================================

-- Seed Default Clinic Administrator (Email: admin@cardio.org | Password: adminPassword123)
INSERT INTO users (name, email, password, role)
SELECT 'Clinic Administrator', 'admin@cardio.org', 'scrypt:32768:8:1$QREZthrf8zC64HjL$116b2e5d86468c6d611c391db540874a706976ce6b7e79e3b4427ef65ca3b10c93d8cfc4ad8b5ef318762b1ce16b48ec8c9c001939df086240922acf6021e810', 'admin'
WHERE NOT EXISTS (SELECT id FROM users WHERE email = 'admin@cardio.org');

-- Seed Demo Patient (Email: samir@gmail.com | Password: Patient@123)
INSERT INTO users (name, email, password, role)
SELECT 'Samir', 'samir@gmail.com', 'scrypt:32768:8:1$TmNOFHhM6xUoIBaL$3a1ac930cd8127cb8808bf8302d295d2083710c46a8102a4d6646101e7c2abb0dfd61a08d9421be0402065faf342c90cd8f882a4676e69efd5fde8ae243a2496', 'patient'
WHERE NOT EXISTS (SELECT id FROM users WHERE email = 'samir@gmail.com');

-- Seed Demo Doctor (Doctor ID: DOC-2026-01 | Email: dr.samir@cardio.org | Password: doctorPassword123)
INSERT INTO doctors (doctor_id, name, email, password, specialization, clinic_hospital, phone)
SELECT 'DOC-2026-01', 'Dr. Samir Sharma', 'dr.samir@cardio.org', 'scrypt:32768:8:1$eYNKuz2i7TSCD2av$3f332f7cddf6b8974e877200464b0eb791458b0bea621f6bad277bcd9f1e77fb109e5534ae31ca9656fb15c0a107a1e574cf8d07836fa4e2193bb07a29635574', 'Cardiologist', 'Cardio Care Clinical Center', '+977-9800000001'
WHERE NOT EXISTS (SELECT id FROM doctors WHERE email = 'dr.samir@cardio.org' OR doctor_id = 'DOC-2026-01');

-- Seed Initial Doctor-Patient Assignment (Demo Doctor -> Demo Patient)
INSERT INTO doctor_patient_assignments (doctor_id, patient_id, assigned_by)
SELECT d.id, u.id, a.id
FROM doctors d
JOIN users u ON u.email = 'samir@gmail.com'
LEFT JOIN users a ON a.email = 'admin@cardio.org'
WHERE d.doctor_id = 'DOC-2026-01'
  AND NOT EXISTS (
      SELECT 1 FROM doctor_patient_assignments dpa
      WHERE dpa.doctor_id = d.id AND dpa.patient_id = u.id
  );
