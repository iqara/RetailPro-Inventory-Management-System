# RetailPro — Inventory Management System

RetailPro is a full-stack inventory management and point-of-sale system designed to help retail businesses manage products, sales, customers, suppliers and inventory across multiple warehouses through a centralized platform.

## Project Overview

RetailPro simplifies retail operations by combining inventory management, transaction processing, warehouse management, business analytics and role-based access control into a single application.

## Key Features

### Inventory Management
- Product registration, editing and deletion
- Product categorization
- Automatic stock updates
- Low-stock and out-of-stock notifications
- Inventory valuation

### Point of Sale (POS)
- Interactive shopping cart
- Automatic transaction calculations
- Cash, M-Pesa and card payment recording
- Sales receipt generation and printing
- Automatic inventory deductions

### Warehouse Management
- Multiple warehouse support
- Warehouse stock allocation
- Stock receiving
- Inter-warehouse stock transfers
- Stock movement tracking
- Automatic warehouse stock deductions during sales

### Customer and Supplier Management
- Customer registration and management
- Supplier registration and management
- Centralized contact information

### Reports and Analytics
- Sales performance analysis
- Top-selling products
- Payment method distribution
- Inventory stock status
- Stock distribution by category
- Warehouse stock distribution
- Custom date-range filtering
- PDF and Excel report exports

### Security and Authentication
- User authentication
- Role-based access control
- Administrator, Manager and Cashier roles
- Protected application views
- Restricted receipt access
- Custom access-denied page
- Environment-based configuration
- Atomic database transactions

### Business Settings
- Business information management
- Password management
- Administrative controls

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Django | Web application framework |
| HTML5 | Page structure |
| CSS3 | User interface styling |
| JavaScript | Interactive functionality |
| SQLite | Database management |
| Django ORM | Database operations |
| Chart.js | Data visualization |
| Git | Version control |
| GitHub | Source code management |

## System Architecture

RetailPro follows Django's Model-View-Template (MVT) architecture, separating database models, application logic and presentation.

Browser → Django URLs → Views → Models / ORM → SQLite Database

## User Roles

| Functionality | Administrator | Manager | Cashier |
|---|---|---|---|
| Dashboard | Yes | Yes | Restricted |
| Point of Sale | Yes | Yes | Yes |
| View Products | Yes | Yes | Yes |
| Add and Edit Products | Yes | Yes | No |
| Delete Products | Yes | No | No |
| Warehouse Management | Yes | Yes | No |
| Supplier Management | Yes | Yes | No |
| Sales Reports | Yes | Yes | No |
| Business Settings | Yes | No | No |

## Project Screenshots

All screenshots contain simulated demonstration data.

### Dashboard

![RetailPro Dashboard](screenshots/dashboard.png)

### Product Management

![Product Management](screenshots/product.png)

### Point of Sale

![Point of Sale](screenshots/pos.png)

### Warehouse Dashboard

![Warehouse Dashboard](screenshots/warehouse_dashboard.png)

### Reports and Analytics

![Reports and Analytics](screenshots/report.png)

### Cashier Dashboard

![Cashier Dashboard](screenshots/cashier_dashboard.png)

## Technical Highlights

- Relational database design using Django ORM
- Database transaction management
- Inventory and warehouse stock reconciliation
- Server-side transaction validation
- Role-based authorization
- Dynamic reporting and data visualization
- Environment variable configuration
- Automated demonstration data generation

## Demonstration Data

RetailPro includes scripts for generating demonstration products, categories, suppliers, customers, warehouse allocations and historical sales.

Generated transactions and financial figures are simulated and do not represent actual commercial activity.

## Project Status

**Development:** Completed

**Testing:** Functional testing completed in a local development environment.

**Deployment:** Local development environment.

**Repository Visibility:** Private.

## Future Improvements

- PostgreSQL database integration
- Barcode scanning
- Automated purchase orders
- Mobile application integration
- Cloud deployment
- Advanced inventory forecasting

## Skills Demonstrated

- Full-stack web development
- Python programming
- Django development
- Database design and management
- Authentication and authorization
- Inventory management
- Data analytics and visualization
- Software testing and debugging
- Version control

## Source Code and Usage

This project is privately maintained. Source code is not publicly available.

Unauthorized copying, redistribution or commercial use is not permitted without the author's permission.

---

**RetailPro — Inventory Management System**

Designed and developed as a full-stack software development portfolio project.