-- ============================================================
--  SmartHealth Private Hospital Database
--  Based on ERD: Patient, Doctor, Department, Appointment,
--                Lab Result, Bill
-- ============================================================

CREATE DATABASE IF NOT EXISTS smarthealth CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE smarthealth;

-- -----------------------------------------------------------
-- DEPARTMENT
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS department (
    dept_id       INT AUTO_INCREMENT PRIMARY KEY,
    dept_name     VARCHAR(100) NOT NULL,
    location      VARCHAR(150),
    contact_no    VARCHAR(20)
);

-- -----------------------------------------------------------
-- DOCTOR
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS doctor (
    doctor_id       INT AUTO_INCREMENT PRIMARY KEY,
    full_name       VARCHAR(150) NOT NULL,
    specialization  VARCHAR(100),
    dept_id         INT,
    FOREIGN KEY (dept_id) REFERENCES department(dept_id) ON DELETE SET NULL
);

-- -----------------------------------------------------------
-- PATIENT
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS patient (
    patient_id    INT AUTO_INCREMENT PRIMARY KEY,
    full_name     VARCHAR(150) NOT NULL,
    date_of_birth DATE,
    gender        ENUM('Male','Female','Other'),
    blood_type    VARCHAR(5),
    address       TEXT,
    phone         VARCHAR(20)
);

-- -----------------------------------------------------------
-- APPOINTMENT
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS appointment (
    appt_id      INT AUTO_INCREMENT PRIMARY KEY,
    patient_id   INT NOT NULL,
    doctor_id    INT NOT NULL,
    appt_date    DATETIME NOT NULL,
    reason       TEXT,
    status       ENUM('Scheduled','Completed','Cancelled') DEFAULT 'Scheduled',
    FOREIGN KEY (patient_id) REFERENCES patient(patient_id) ON DELETE CASCADE,
    FOREIGN KEY (doctor_id)  REFERENCES doctor(doctor_id)  ON DELETE CASCADE
);

-- -----------------------------------------------------------
-- LAB RESULT
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS lab_result (
    lab_id      INT AUTO_INCREMENT PRIMARY KEY,
    patient_id  INT NOT NULL,
    appt_id     INT,
    test_name   VARCHAR(150) NOT NULL,
    test_date   DATE NOT NULL,
    results     TEXT,
    remarks     TEXT,
    FOREIGN KEY (patient_id) REFERENCES patient(patient_id) ON DELETE CASCADE,
    FOREIGN KEY (appt_id)    REFERENCES appointment(appt_id) ON DELETE SET NULL
);

-- -----------------------------------------------------------
-- BILL
-- -----------------------------------------------------------
CREATE TABLE IF NOT EXISTS bill (
    bill_id         INT AUTO_INCREMENT PRIMARY KEY,
    patient_id      INT NOT NULL,
    appt_id         INT,
    bill_date       DATE NOT NULL,
    total_amount    DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    payment_method  ENUM('Cash','Card','Mobile Money','Insurance') DEFAULT 'Cash',
    payment_date    DATE,
    FOREIGN KEY (patient_id) REFERENCES patient(patient_id) ON DELETE CASCADE,
    FOREIGN KEY (appt_id)    REFERENCES appointment(appt_id) ON DELETE SET NULL
);

-- -----------------------------------------------------------
-- SEED DATA
-- -----------------------------------------------------------
INSERT INTO department (dept_name, location, contact_no) VALUES
('General Medicine',  'Block A, Floor 1', '0211-100001'),
('Paediatrics',       'Block B, Floor 2', '0211-100002'),
('Cardiology',        'Block C, Floor 3', '0211-100003'),
('Laboratory',        'Block A, Floor 0', '0211-100004'),
('Orthopaedics',      'Block D, Floor 1', '0211-100005');

INSERT INTO doctor (full_name, specialization, dept_id) VALUES
('Dr. Chanda Mwale',  'General Practitioner', 1),
('Dr. Grace Phiri',   'Paediatrician',         2),
('Dr. James Banda',   'Cardiologist',          3),
('Dr. Reuben Tembo',  'Orthopaedic Surgeon',   5);

INSERT INTO patient (full_name, date_of_birth, gender, blood_type, address, phone) VALUES
('Alice Mutale',  '1990-04-12', 'Female', 'O+',  'Chilenje, Lusaka',  '0977111222'),
('Brian Zulu',    '1985-08-23', 'Male',   'A+',  'Matero, Lusaka',    '0966333444'),
('Carol Phiri',   '2001-01-05', 'Female', 'B-',  'Kabulonga, Lusaka', '0955555666');
