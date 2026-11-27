
-- 1. Create database
CREATE DATABASE SMART_OPD;

USE SMART_OPD;


-- 2. Departments table
CREATE TABLE departments (
    department_id INT AUTO_INCREMENT PRIMARY KEY,
    department_name VARCHAR(100) NOT NULL UNIQUE
);


-- 3. Doctors table
CREATE TABLE doctors (
    doctor_id INT AUTO_INCREMENT PRIMARY KEY,
    doctor_name VARCHAR(100) NOT NULL,
    department_id INT NOT NULL,
    consultation_fee DECIMAL(10,2),
    is_available BOOLEAN DEFAULT TRUE,

    FOREIGN KEY (department_id)
    REFERENCES departments(department_id)
);


-- 4. Patients table
CREATE TABLE patients (
    patient_id INT AUTO_INCREMENT PRIMARY KEY,
    patient_name VARCHAR(100) NOT NULL,
    age INT,
    gender VARCHAR(20),
    phone VARCHAR(15),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- 5. Appointments table
CREATE TABLE appointments (
    appointment_id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id INT NOT NULL,
    doctor_id INT NOT NULL,

    appointment_date DATE NOT NULL,
    appointment_time TIME NOT NULL,

    appointment_type VARCHAR(20) DEFAULT 'SCHEDULED',
    appointment_status VARCHAR(20) DEFAULT 'BOOKED',

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (patient_id)
    REFERENCES patients(patient_id),

    FOREIGN KEY (doctor_id)
    REFERENCES doctors(doctor_id)
);


-- 6. Queue table
CREATE TABLE opd_queue (
    queue_id INT AUTO_INCREMENT PRIMARY KEY,
    appointment_id INT NOT NULL UNIQUE,
    token_number INT NOT NULL,
    queue_status VARCHAR(20) DEFAULT 'WAITING',
    check_in_time DATETIME,

    FOREIGN KEY (appointment_id)
    REFERENCES appointments(appointment_id)
);


-- 7. Consultations table
CREATE TABLE consultations (
    consultation_id INT AUTO_INCREMENT PRIMARY KEY,
    appointment_id INT NOT NULL UNIQUE,
    consultation_start DATETIME,
    consultation_end DATETIME,
    consultation_status VARCHAR(20) DEFAULT 'PENDING',

    FOREIGN KEY (appointment_id)
    REFERENCES appointments(appointment_id)
);


-- Check all tables
SHOW TABLES;


USE SMART_OPD;

-- 1. Insert departments
INSERT INTO departments (department_name)
VALUES
('Cardiology'),
('Orthopaedics'),
('Neurology'),
('General Medicine'),
('Dermatology');


-- 2. Insert doctors
INSERT INTO doctors
(doctor_name, department_id, consultation_fee)
VALUES
('Dr. Amit Sharma', 1, 500),
('Dr. Priya Das', 1, 600),
('Dr. Rahul Verma', 2, 400),
('Dr. Sneha Rao', 2, 450),
('Dr. Arjun Patel', 3, 700),
('Dr. Neha Singh', 3, 650),
('Dr. Rajesh Kumar', 4, 300),
('Dr. Ananya Mohanty', 4, 350),
('Dr. Karan Mehta', 5, 400),
('Dr. Pooja Mishra', 5, 450);


-- 3. Insert patients
INSERT INTO patients
(patient_name, age, gender, phone)
VALUES
('Aarav Das', 25, 'Male', '9000000001'),
('Priya Sharma', 32, 'Female', '9000000002'),
('Rahul Kumar', 45, 'Male', '9000000003'),
('Sneha Patel', 28, 'Female', '9000000004'),
('Ankit Verma', 52, 'Male', '9000000005'),
('Neha Rao', 38, 'Female', '9000000006'),
('Rohan Singh', 30, 'Male', '9000000007'),
('Ananya Das', 41, 'Female', '9000000008'),
('Vikash Mishra', 60, 'Male', '9000000009'),
('Pooja Gupta', 26, 'Female', '9000000010'),
('Amit Mohanty', 48, 'Male', '9000000011'),
('Kavita Das', 35, 'Female', '9000000012'),
('Sahil Roy', 22, 'Male', '9000000013'),
('Ritika Sen', 55, 'Female', '9000000014'),
('Manoj Sahu', 63, 'Male', '9000000015'),
('Divya Nair', 29, 'Female', '9000000016'),
('Kunal Jain', 40, 'Male', '9000000017'),
('Meera Rao', 34, 'Female', '9000000018'),
('Suman Behera', 50, 'Male', '9000000019'),
('Nisha Patel', 31, 'Female', '9000000020');


-- 4. Insert appointments
INSERT INTO appointments
(patient_id, doctor_id, appointment_date,
 appointment_time, appointment_type)
VALUES
(1, 1, '2026-11-19', '10:00:00', 'SCHEDULED'),
(2, 1, '2026-11-19', '10:15:00', 'SCHEDULED'),
(3, 1, '2026-11-19', '10:30:00', 'SCHEDULED'),
(4, 1, '2026-11-19', '10:45:00', 'SCHEDULED'),
(5, 2, '2026-11-19', '10:00:00', 'SCHEDULED'),
(6, 2, '2026-11-19', '10:15:00', 'SCHEDULED'),
(7, 3, '2026-11-19', '10:00:00', 'SCHEDULED'),
(8, 3, '2026-11-19', '10:15:00', 'SCHEDULED'),
(9, 4, '2026-11-19', '10:00:00', 'SCHEDULED'),
(10, 4, '2026-11-19', '10:15:00', 'SCHEDULED'),
(11, 5, '2026-11-19', '10:00:00', 'SCHEDULED'),
(12, 5, '2026-11-19', '10:15:00', 'SCHEDULED'),
(13, 6, '2026-11-19', '10:00:00', 'SCHEDULED'),
(14, 6, '2026-11-19', '10:15:00', 'SCHEDULED'),
(15, 7, '2026-11-19', '10:00:00', 'SCHEDULED'),
(16, 7, '2026-11-19', '10:15:00', 'SCHEDULED'),
(17, 8, '2026-11-19', '10:00:00', 'SCHEDULED'),
(18, 8, '2026-11-19', '10:15:00', 'SCHEDULED'),
(19, 9, '2026-11-19', '10:00:00', 'SCHEDULED'),
(20, 10, '2026-11-19', '10:00:00', 'SCHEDULED');


-- 5. Insert queue records
INSERT INTO opd_queue
(appointment_id, token_number, queue_status, check_in_time)
SELECT
    appointment_id,
    ROW_NUMBER() OVER (
        PARTITION BY doctor_id, appointment_date
        ORDER BY appointment_time, appointment_id
    ),
    'WAITING',
    NULL
FROM appointments;


-- 6. Insert consultation records
INSERT INTO consultations
(appointment_id, consultation_status)
SELECT appointment_id, 'PENDING'
FROM appointments;


-- Verify data
SELECT * FROM departments;
SELECT * FROM doctors;
SELECT * FROM patients;
SELECT * FROM appointments;
SELECT * FROM opd_queue;
SELECT * FROM consultations;

SELECT
    D.DOCTOR_ID,
    D.DOCTOR_NAME,
    DP.DEPARTMENT_NAME
FROM DOCTORS D
JOIN DEPARTMENTS DP
ON D.DEPARTMENT_ID = DP.DEPARTMENT_ID;

SELECT
    P.PATIENT_NAME,
    D.DOCTOR_NAME,
    DP.DEPARTMENT_NAME,
    A.APPOINTMENT_DATE,
    A.APPOINTMENT_TIME,
    A.APPOINTMENT_STATUS
FROM APPOINTMENTS A
JOIN PATIENTS P
ON A.PATIENT_ID = P.PATIENT_ID
JOIN DOCTORS D
ON A.DOCTOR_ID = D.DOCTOR_ID
JOIN DEPARTMENTS DP
ON D.DEPARTMENT_ID = DP.DEPARTMENT_ID;

SELECT
    D.DOCTOR_NAME,
    COUNT(A.APPOINTMENT_ID) AS TOTAL_APPOINTMENTS
FROM DOCTORS D
LEFT JOIN APPOINTMENTS A
ON D.DOCTOR_ID = A.DOCTOR_ID
GROUP BY D.DOCTOR_ID, D.DOCTOR_NAME
ORDER BY TOTAL_APPOINTMENTS DESC;
