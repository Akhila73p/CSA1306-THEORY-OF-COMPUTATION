-- OrderFlow: E-Commerce Order Management & Workflow Validation System Using Finite Automata
-- Complete MySQL Schema (Starts completely empty)

CREATE DATABASE IF NOT EXISTS orderflow_db;
USE orderflow_db;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    phone VARCHAR(20),
    password_hash VARCHAR(255) NOT NULL,
    dob VARCHAR(50),
    gender VARCHAR(20),
    address TEXT,
    notification_email TINYINT(1) DEFAULT 1,
    notification_sms TINYINT(1) DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_id VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    category VARCHAR(100),
    description TEXT,
    price DECIMAL(10,2) NOT NULL,
    stock_quantity INT DEFAULT 0,
    image_url VARCHAR(500),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id VARCHAR(50) UNIQUE NOT NULL,
    user_id INT,
    customer_name VARCHAR(255),
    customer_email VARCHAR(255),
    customer_phone VARCHAR(50),
    product_id INT NOT NULL,
    product_name VARCHAR(255),
    quantity INT NOT NULL,
    total_amount DECIMAL(10,2) NOT NULL,
    status VARCHAR(30) DEFAULT 'placed',
    shipping_address TEXT,
    payment_method VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS workflow_exceptions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id VARCHAR(50),
    from_state VARCHAR(50),
    to_state VARCHAR(50),
    error_message TEXT,
    user_id INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS order_status_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id VARCHAR(50) NOT NULL,
    status VARCHAR(50) NOT NULL,
    notes TEXT,
    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Seed initial product catalog
INSERT IGNORE INTO products (product_id, name, category, description, price, stock_quantity, image_url) VALUES
('PROD-1001', 'Ergonomic Laptop Backpack', 'Bags & Accessories', 'Weather-resistant 15.6" laptop backpack with padded ergonomic straps, USB port, and anti-theft compartments.', 1499.00, 45, 'https://images.unsplash.com/photo-1553062407-98eeb64c6a62?w=500&auto=format&fit=crop'),
('PROD-1002', 'AMOLED Smart Fitness Watch', 'Electronics', 'Waterproof fitness smartwatch with heart rate monitoring, SpO2 sensor, sleep tracker, and 14-day battery life.', 3499.00, 30, 'https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=500&auto=format&fit=crop'),
('PROD-1003', 'Active Noise-Cancelling Headphones', 'Electronics', 'Over-ear wireless Bluetooth headphones with hybrid ANC, 40-hour playback, and ultra-plush cushions.', 2899.00, 50, 'https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=500&auto=format&fit=crop'),
('PROD-1004', 'Portable Waterproof Bluetooth Speaker', 'Electronics', 'Compact IPX7 waterproof outdoor speaker with deep bass radiator, 360-degree sound, and 12-hour playtime.', 1899.00, 60, 'https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?w=500&auto=format&fit=crop'),
('PROD-1005', '20000mAh Fast-Charging Power Bank', 'Electronics', 'High-capacity battery pack with 22.5W Power Delivery, dual USB-C ports, and intelligent digital LED display.', 1299.00, 80, 'https://images.unsplash.com/photo-1609592424109-dd9892f1b177?w=500&auto=format&fit=crop'),
('PROD-1006', 'RGB Mechanical Gaming Keyboard', 'Electronics', 'Hot-swappable tactile mechanical switches with dynamic RGB backlighting and aircraft-grade aluminum top plate.', 2499.00, 35, 'https://images.unsplash.com/photo-1587829741301-dc798b83add3?w=500&auto=format&fit=crop'),
('PROD-1007', 'Wireless Ergonomic Optical Mouse', 'Electronics', 'Rechargeable 2.4GHz silent optical mouse with adjustable DPI levels and contoured vertical ergonomic grip.', 899.00, 70, 'https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?w=500&auto=format&fit=crop'),
('PROD-1008', 'Classic Ring-Spun Cotton T-Shirt', 'Clothing', '100% combed ring-spun organic breathable cotton t-shirt with reinforced crew neck and comfortable relaxed fit.', 599.00, 100, 'https://images.unsplash.com/photo-1521572267360-ee0c2909d518?w=500&auto=format&fit=crop');
