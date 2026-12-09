# INDUSTRIAL INTELLIGENCE HUB
## Software Requirements Specification (SRS)

**Document ID:** IIH-SRS-001  
**Version:** 1.0  
**Status:** Baseline Specification  
**Product:** Industrial Intelligence Hub  
**Document Type:** Software Requirements Specification  
**Target Release:** V1 — Minimum Viable Product  
**Business Domain:** Industrial Performance Management & Business Intelligence  
**Target Users:** Industrial SMEs, Production Managers, Quality Managers and Industrial Consultants

---

# TABLE OF CONTENTS

1. Project Overview
2. Business Context and Objectives
3. Product Scope
4. Stakeholders and User Roles
5. Functional Requirements
6. User Stories and Use Cases
7. Business Rules and KPI Definitions
8. Data Architecture and Database Design
9. Technical Architecture
10. User Interface Specifications
11. Data Import and Validation Specifications
12. Security and Multi-Tenancy
13. Non-Functional Requirements
14. Reporting and Export Specifications
15. Testing and Quality Assurance
16. Acceptance Criteria
17. Deployment and DevOps
18. Development Roadmap
19. Out-of-Scope Features
20. Assumptions, Constraints and Open Decisions
21. Development Instructions for AI Coding Agents

---

# 1. PROJECT OVERVIEW

## 1.1 Product Description

Industrial Intelligence Hub (IIH) is a web-based industrial Business Intelligence platform designed to help small and medium-sized manufacturing companies centralize, analyze and monitor their operational performance.

The platform provides a unified environment for importing industrial data, validating its quality, calculating Key Performance Indicators (KPIs), visualizing operational performance and generating management reports.

The initial release focuses on three core capabilities:

- Production Performance Monitoring.
- Industrial Data Quality Management.
- Quality Performance Analytics.

The platform will initially work with Excel and CSV files, without requiring integration with an existing ERP, MES or Manufacturing Execution System.

## 1.2 Business Problem

Many industrial SMEs manage their operational information through multiple disconnected sources:

- Excel production reports.
- Quality inspection spreadsheets.
- Maintenance records.
- Production planning files.
- Manually prepared management reports.

These practices create several problems:

1. Fragmented operational information.
2. Repetitive manual reporting.
3. Inconsistent KPI calculations.
4. Limited visibility into production losses.
5. Difficult identification of recurring quality issues.
6. Delayed decision-making.
7. Poor traceability of historical data.

Industrial Intelligence Hub aims to address these problems through a centralized, structured and configurable analytics environment.

## 1.3 Product Vision

**Transform industrial operational data into reliable, understandable and actionable business intelligence.**

The platform must be simple enough for an SME to adopt while maintaining a technical architecture capable of supporting future SaaS expansion.

## 1.4 Product Positioning

Industrial Intelligence Hub is not intended to replace:

- ERP systems.
- MES platforms.
- CMMS/GMAO solutions.
- SCADA systems.
- Existing industrial control systems.

It acts as an analytics and reporting layer that can consolidate data from these systems when appropriate integrations become available.

---

# 2. BUSINESS CONTEXT AND OBJECTIVES

## 2.1 Primary Business Objectives

The platform must:

BO-01: Reduce the time required to prepare industrial performance reports.

BO-02: Provide standardized and traceable KPI calculations.

BO-03: Improve visibility into production losses and quality problems.

BO-04: Centralize operational information from multiple files.

BO-05: Enable historical performance comparisons.

BO-06: Provide an affordable analytics solution for SMEs.

BO-07: Support customized implementations for different industrial customers.

## 2.2 Success Indicators

The following are proposed product acceptance targets, not guaranteed customer outcomes.

| Indicator | Target |
|---|---:|
| Successful import of valid sample files | 100% |
| KPI calculation consistency with reference tests | 100% |
| Successful tenant isolation tests | 100% |
| Dashboard initial loading | Under 5 seconds for reference dataset |
| Data validation feedback | Under 10 seconds for reference dataset |
| Export generation | Under 10 seconds for reference dataset |
| Critical security vulnerabilities | 0 unresolved |

Reference dataset: up to 100,000 production records on a documented development environment.

Performance targets must be measured under controlled conditions and documented.

---

# 3. PRODUCT SCOPE

## 3.1 Features Included in V1

The first release must include:

**Module 1 — Authentication and Organization Management**
- User login and logout.
- Organization identification.
- Role-based permissions.
- Tenant-level data isolation.

**Module 2 — Data Management**
- Excel and CSV upload.
- File validation.
- Column mapping.
- Data preview.
- Import history.
- Error reporting.

**Module 3 — Data Quality**
- Missing value detection.
- Duplicate detection.
- Invalid data detection.
- Data type validation.
- Data quality summary.

**Module 4 — Production Analytics**
- Production volume tracking.
- Planned production time.
- Operating time.
- Downtime tracking.
- Availability calculation.
- Performance calculation.
- Quality rate calculation.
- OEE/TRS calculation.

**Module 5 — Quality Analytics**
- Total production.
- Good production.
- Rejected production.
- Defect categories.
- Rejection rate.
- Pareto analysis.

**Module 6 — Reporting**
- Interactive dashboards.
- Date filters.
- Production line filters.
- Product filters.
- PDF report export.
- Excel data export.

## 3.2 Features Reserved for Future Releases

The following features must not be implemented in V1 unless explicitly approved:

- Predictive maintenance.
- Real-time IoT connectivity.
- PLC and SCADA integration.
- SAP integration.
- Automatic ERP synchronization.
- AI-based autonomous recommendations.
- Advanced forecasting.
- Mobile application.
- Advanced workflow automation.
- Advanced billing and subscription management.

The architecture should allow these features to be added without redesigning the entire application.

---

# 4. STAKEHOLDERS AND USER ROLES

## 4.1 User Types

### Platform Administrator

Responsible for managing the platform.

Permissions:
- Manage organizations.
- Manage platform configuration.
- View platform-level operational information.
- Manage user access when authorized.

A platform administrator must not automatically receive access to customer operational datasets without an explicit authorized support procedure.

### Organization Administrator

Responsible for managing a customer's organization.

Permissions:
- Manage organization users.
- Create and manage production lines.
- Manage product references.
- Configure import mappings.
- View all organization dashboards.
- Manage organization data.

### Production Manager

Responsible for production performance.

Permissions:
- View production dashboards.
- Import production data.
- View downtime records.
- Analyze TRS.
- Export reports.

### Quality Manager

Responsible for quality performance.

Permissions:
- View quality indicators.
- Import quality records.
- Analyze defects.
- Generate quality reports.

### Viewer

Read-only user.

Permissions:
- View authorized dashboards.
- Apply filters.
- Download permitted reports.

The V1 may implement Production Manager and Quality Manager as separate roles or as a configurable manager permission group, provided the access restrictions are enforced.

## 4.2 Role-Permission Matrix

| Function | Platform Admin | Org Admin | Manager | Viewer |
|---|---|---|---|---|
| Manage organizations | Yes | No | No | No |
| Manage users | Authorized | Yes | No | No |
| Import data | No by default | Yes | Yes | No |
| Manage production lines | No by default | Yes | No | No |
| View production KPIs | Support access only | Yes | Yes | Yes |
| View quality KPIs | Support access only | Yes | Yes | Yes |
| Export reports | Authorized | Yes | Yes | Configurable |
| Delete imported batches | Authorized | Yes | Restricted | No |

---

# 5. FUNCTIONAL REQUIREMENTS

Requirements are identified using the prefix FR.

Priority definitions:

- MUST: Required for V1.
- SHOULD: Important but can be deferred if necessary.
- COULD: Optional improvement.

## 5.1 Authentication and Organization Management

**FR-001 — User Authentication [MUST]**

The system shall allow registered users to authenticate securely.

**FR-002 — User Logout [MUST]**

The system shall allow authenticated users to terminate their session.

**FR-003 — Organization Identification [MUST]**

Each authenticated user shall belong to an organization, except authorized platform administrators.

**FR-004 — Role-Based Access Control [MUST]**

The system shall restrict operations according to user permissions.

**FR-005 — User Management [SHOULD]**

Organization administrators shall be able to invite, deactivate and manage organization users.

**FR-006 — Session Management [MUST]**

The system shall enforce session expiration and secure session handling.

## 5.2 Data Import

**FR-007 — File Upload [MUST]**

Users with appropriate permissions shall be able to upload CSV and XLSX files.

Supported formats:
- CSV.
- XLSX.

Maximum upload size for the initial deployment: 20 MB, configurable.

**FR-008 — File Preview [MUST]**

The system shall display a preview of uploaded data before import.

The preview must show:
- Column names.
- Sample records.
- Total row count.
- Detected data types.
- Missing values.

**FR-009 — Column Mapping [MUST]**

Users shall be able to map imported columns to the platform's standardized data fields.

**FR-010 — Validation [MUST]**

The system shall validate:
- Required columns.
- Data types.
- Numeric values.
- Date formats.
- Negative quantities.
- Referential integrity.
- Duplicate records.

**FR-011 — Import Confirmation [MUST]**

The system shall require user confirmation before committing validated records.

**FR-012 — Import History [MUST]**

The system shall retain:
- Original filename.
- Uploading user.
- Import date.
- Organization.
- Import status.
- Total records.
- Accepted records.
- Rejected records.

**FR-013 — Import Error Report [MUST]**

The system shall identify errors by row and field and provide an exportable error report.

**FR-014 — Duplicate Import Protection [MUST]**

The system shall prevent accidental reprocessing of an identical file or identical business records.

A file fingerprint may be used as an initial protection mechanism. Business-level duplicate detection must also be implemented.

**FR-015 — Import Rollback [MUST]**

An unsuccessful import must not leave partially committed operational records.

An authorized user shall be able to cancel an import batch through a controlled process.

## 5.3 Data Quality Management

**FR-016 — Missing Values Detection [MUST]**

The system shall identify missing values in required and optional fields.

**FR-017 — Duplicate Detection [MUST]**

The system shall identify duplicated records using configurable business keys.

**FR-018 — Invalid Values Detection [MUST]**

Examples:
- Negative production quantity.
- End timestamp earlier than start timestamp.
- Invalid product identifier.
- Unknown production line.
- Good quantity greater than total quantity.

**FR-019 — Data Quality Score [SHOULD]**

The system may calculate a quality score based on valid, complete and unique records.

The scoring formula must be documented and must not replace detailed validation results.

## 5.4 Production Analytics

**FR-020 — Production Monitoring [MUST]**

The platform shall display production volume by:
- Date.
- Production line.
- Product.
- Shift.

**FR-021 — Availability Calculation [MUST]**

The platform shall calculate production availability.

**FR-022 — Performance Calculation [MUST]**

The platform shall calculate production performance.

**FR-023 — Quality Calculation [MUST]**

The platform shall calculate production quality.

**FR-024 — OEE/TRS Calculation [MUST]**

The platform shall calculate the Overall Equipment Effectiveness indicator.

**FR-025 — Downtime Analysis [MUST]**

The platform shall aggregate downtime by:
- Reason.
- Production line.
- Date.
- Duration.

**FR-026 — Historical Comparison [MUST]**

Users shall be able to compare performance between two periods.

## 5.5 Quality Analytics

**FR-027 — Defect Tracking [MUST]**

The system shall track rejected quantities and defect categories.

**FR-028 — Rejection Rate [MUST]**

The system shall calculate the rejected quantity divided by total production quantity.

**FR-029 — Pareto Analysis [MUST]**

The system shall display defect categories ranked by their contribution to total rejected quantities.

**FR-030 — Quality Trends [SHOULD]**

The system should display quality trends over time.

## 5.6 Reporting

**FR-031 — Dashboard Filters [MUST]**

All applicable dashboards shall support date and production-line filters.

**FR-032 — PDF Export [MUST]**

The platform shall generate PDF reports containing the selected period, filters, KPIs and charts.

**FR-033 — Excel Export [MUST]**

Users shall be able to export authorized underlying records.

**FR-034 — Report Traceability [SHOULD]**

Reports should display their generation date and organization.

---

# 6. USER STORIES AND USE CASES

## 6.1 User Stories

### US-001 — Upload Production Data

As a Production Manager, I want to upload a production Excel file so that I can analyze production performance.

Acceptance conditions:
- File format is supported.
- Data preview is displayed.
- Required columns are validated.
- Errors are explained.
- Import is confirmed before storage.

### US-002 — View Production Performance

As a Production Manager, I want to view production KPIs so that I can understand the performance of my production lines.

Acceptance conditions:
- TRS is calculated correctly.
- Availability, performance and quality are visible.
- Results can be filtered by date and line.
- Zero-denominator cases are handled safely.

### US-003 — Analyze Production Losses

As a Production Manager, I want to identify the main downtime causes so that I can prioritize improvement actions.

Acceptance conditions:
- Downtime is grouped by cause.
- Total downtime is displayed.
- A Pareto chart is available.
- Results respect selected filters.

### US-004 — Analyze Quality Defects

As a Quality Manager, I want to identify the most frequent defects so that I can prioritize corrective actions.

Acceptance conditions:
- Defect categories are ranked.
- Rejected quantities are visible.
- Rejection rate is calculated correctly.

### US-005 — Export Reports

As a Manager, I want to export a report so that I can share operational results with management.

Acceptance conditions:
- Report contains the selected period.
- KPI values match dashboard values.
- Organization identity is displayed.
- Exported data respects user permissions.

### US-006 — Isolate Company Data

As an Organization Administrator, I want to ensure that my company's data is isolated so that other customers cannot access it.

Acceptance conditions:
- Queries are restricted to the authenticated organization.
- Unauthorized organization identifiers are rejected.
- Direct database access policies are tested.

### US-007 — Review Import History

As an Organization Administrator, I want to review previous imports so that I can trace where the operational data came from.

Acceptance conditions:
- Filename and upload date are available.
- Import status is displayed.
- Accepted and rejected row counts are available.

## 6.2 Primary Use Case: Production Data Import

**Actor:** Production Manager.

**Preconditions:**
- User is authenticated.
- User belongs to an active organization.
- User has import permission.
- A supported file is available.

**Main flow:**

1. User opens Data Import.
2. User selects Production Data.
3. User uploads an XLSX or CSV file.
4. System validates the file format.
5. System displays a preview.
6. User maps the file columns.
7. System validates the data.
8. System displays validation results.
9. User confirms the import.
10. System creates an import batch.
11. Valid records are committed transactionally.
12. Import history is updated.
13. The user can navigate to Production Analytics.

**Alternative flow:**

If validation errors exist:
- System displays the errors.
- User can download an error report.
- User may correct the source file and retry.
- Invalid records must not silently enter official KPI calculations.

---

# 7. BUSINESS RULES AND KPI DEFINITIONS

This section is critical. KPI calculations must be implemented consistently and independently of the user interface.

## 7.1 General Calculation Rules

BR-001: All KPI calculations must be performed by a dedicated Python business logic module.

BR-002: Dashboards must never implement their own independent KPI formulas.

BR-003: The same dataset and filter configuration must always produce the same KPI results.

BR-004: Missing or invalid input values must not be silently replaced with zero unless explicitly specified.

BR-005: KPI calculations must respect the selected organization, period, production line and product.

BR-006: Calculations must retain sufficient precision internally. Display rounding must not modify stored source values.

BR-007: KPI aggregation must use underlying numerators and denominators rather than averaging individual percentages.

## 7.2 Production Time Definitions

The platform shall distinguish:

**Scheduled Time:** Total time allocated to the production schedule.

**Planned Production Time:** Scheduled time minus excluded planned shutdowns.

**Unplanned Downtime:** Time lost due to unplanned production interruptions.

**Operating Time:** Planned Production Time minus Unplanned Downtime.

**Ideal Production Time:** Ideal Cycle Time multiplied by Total Production Quantity.

These definitions are mandatory for consistent TRS calculations.

## 7.3 Availability

Formula:

Availability = Operating Time / Planned Production Time

Where:

Operating Time = Planned Production Time - Unplanned Downtime.

Example:

Planned Production Time = 420 minutes.

Unplanned Downtime = 60 minutes.

Operating Time = 360 minutes.

Availability = 360 / 420 = 85.71%.

Business constraints:
- Planned Production Time must be greater than zero.
- Unplanned Downtime must not exceed Planned Production Time.
- Availability must be between 0% and 100%.

## 7.4 Performance

Formula:

Performance = Ideal Production Time / Operating Time.

Ideal Production Time = Ideal Cycle Time × Total Production Quantity.

Example:

Ideal Cycle Time = 0.5 minutes/unit.

Total Production = 600 units.

Operating Time = 360 minutes.

Ideal Production Time = 300 minutes.

Performance = 300 / 360 = 83.33%.

Performance may exceed 100% if the configured ideal cycle time is incorrect or the source data is inconsistent.

The system must flag such cases for review instead of silently capping the result at 100%.

## 7.5 Quality Rate

Formula:

Quality Rate = Good Quantity / Total Production Quantity.

Example:

Total Production = 600 units.

Rejected Quantity = 30 units.

Good Quantity = 570 units.

Quality Rate = 570 / 600 = 95%.

Constraints:
- Total production must be greater than zero.
- Good quantity must not exceed total production.
- Rejected quantity must not exceed total production.

## 7.6 Overall Equipment Effectiveness (OEE/TRS)

Formula:

OEE = Availability × Performance × Quality Rate.

Example:

Availability = 85.71%.

Performance = 83.33%.

Quality = 95%.

OEE = 0.8571 × 0.8333 × 0.95.

OEE ≈ 67.86%.

The displayed result should be approximately 67.86%.

The platform must display the three components alongside the final OEE.

## 7.7 Aggregation Rules

A critical requirement: do not calculate overall OEE by taking the simple average of daily OEE percentages.

Correct aggregation:

Availability (period) = SUM(Operating Time) / SUM(Planned Production Time).

Performance (period) = SUM(Ideal Production Time) / SUM(Operating Time).

Quality (period) = SUM(Good Quantity) / SUM(Total Production Quantity).

OEE (period) = Aggregated Availability × Aggregated Performance × Aggregated Quality.

This approach avoids misleading results when production volumes or operating times differ across shifts and lines.

## 7.8 Downtime Classification

Downtime categories shall be configurable.

Initial default categories:
- Mechanical Failure.
- Electrical Failure.
- Changeover.
- Material Shortage.
- Quality Stop.
- Operator Unavailability.
- Other.

The platform must distinguish planned and unplanned events.

Only downtime classified as unplanned and occurring within the relevant planned production period is deducted from planned production time.

A planned changeover is not automatically excluded from the OEE denominator. Its treatment must follow the organization's configured production-time policy.

## 7.9 Data Consistency Rules

The following conditions must be validated:

- Production quantity ≥ 0.
- Good quantity ≥ 0.
- Rejected quantity ≥ 0.
- Good quantity + rejected quantity = total production quantity, when the chosen production model defines these quantities as mutually exclusive and exhaustive.
- Ideal cycle time > 0.
- Operating time ≥ 0.
- Planned production time > 0 for OEE calculation.
- Downtime duration ≥ 0.
- End timestamp ≥ start timestamp.
- Production line must exist.
- Organization references must match.

If an industrial process allows rework, multiple defect occurrences per unit or scrap quantities that do not map directly to unique units, the quality data model must be extended before using the simple good/rejected reconciliation rule.

## 7.10 Zero and Missing Denominator Handling

If Planned Production Time = 0:
- Availability = NULL.
- OEE = NULL.

If Operating Time = 0:
- Performance = NULL.
- OEE = NULL.

If Total Production Quantity = 0:
- Quality Rate = NULL.
- OEE = NULL.

The dashboard must display "N/A" rather than zero for undefined ratios.

---

# 8. DATA ARCHITECTURE AND DATABASE DESIGN

## 8.1 Database Technology

Primary database: PostgreSQL.

ORM: SQLAlchemy.

Database migrations: Alembic.

The database must use normalized relational structures and enforce referential integrity.

## 8.2 Entity Relationship Overview

Core entities:

- Organization.
- User.
- User Membership.
- Production Line.
- Product.
- Shift.
- Production Record.
- Downtime Event.
- Quality Record.
- Import Batch.
- Import Error.

Relationships:

- One organization has multiple users.
- One organization has multiple production lines.
- One organization has multiple products.
- One production line has multiple production records.
- One production record may have multiple downtime events.
- One production record may have multiple quality records.
- One organization has multiple import batches.
- One import batch may contain multiple import errors.

## 8.3 Database Tables

### TABLE: organizations

| Field | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| name | VARCHAR(150) | NOT NULL |
| slug | VARCHAR(100) | UNIQUE, NOT NULL |
| industry_type | VARCHAR(100) | NULL |
| country | VARCHAR(100) | NULL |
| timezone | VARCHAR(64) | NOT NULL |
| status | VARCHAR(20) | NOT NULL |
| created_at | TIMESTAMPTZ | NOT NULL |
| updated_at | TIMESTAMPTZ | NOT NULL |

### TABLE: users

| Field | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| email | VARCHAR(255) | UNIQUE, NOT NULL |
| full_name | VARCHAR(150) | NOT NULL |
| auth_provider_id | VARCHAR(255) | UNIQUE |
| status | VARCHAR(20) | NOT NULL |
| created_at | TIMESTAMPTZ | NOT NULL |

Authentication credentials should be managed by a trusted identity provider in production. Do not store plaintext passwords.

### TABLE: memberships

| Field | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| organization_id | UUID | FK |
| user_id | UUID | FK |
| role | VARCHAR(30) | NOT NULL |
| status | VARCHAR(20) | NOT NULL |
| created_at | TIMESTAMPTZ | NOT NULL |

Unique constraint: organization_id + user_id.

### TABLE: production_lines

| Field | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| organization_id | UUID | FK, NOT NULL |
| code | VARCHAR(50) | NOT NULL |
| name | VARCHAR(150) | NOT NULL |
| description | TEXT | NULL |
| status | VARCHAR(20) | NOT NULL |
| created_at | TIMESTAMPTZ | NOT NULL |

Unique constraint: organization_id + code.

### TABLE: products

| Field | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| organization_id | UUID | FK, NOT NULL |
| code | VARCHAR(80) | NOT NULL |
| name | VARCHAR(150) | NOT NULL |
| unit_of_measure | VARCHAR(20) | NOT NULL |
| ideal_cycle_time_seconds | NUMERIC(12,4) | NOT NULL |
| status | VARCHAR(20) | NOT NULL |
| created_at | TIMESTAMPTZ | NOT NULL |

Unique constraint: organization_id + code.

### TABLE: shifts

| Field | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| organization_id | UUID | FK, NOT NULL |
| code | VARCHAR(30) | NOT NULL |
| name | VARCHAR(100) | NOT NULL |
| start_time | TIME | NULL |
| end_time | TIME | NULL |

Unique constraint: organization_id + code.

### TABLE: import_batches

| Field | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| organization_id | UUID | FK, NOT NULL |
| uploaded_by | UUID | FK, NOT NULL |
| filename | VARCHAR(255) | NOT NULL |
| file_hash | VARCHAR(64) | NOT NULL |
| import_type | VARCHAR(30) | NOT NULL |
| status | VARCHAR(30) | NOT NULL |
| total_rows | INTEGER | NOT NULL |
| accepted_rows | INTEGER | NOT NULL |
| rejected_rows | INTEGER | NOT NULL |
| uploaded_at | TIMESTAMPTZ | NOT NULL |
| completed_at | TIMESTAMPTZ | NULL |

Unique constraint: organization_id + file_hash, where applicable to identical-file protection.

### TABLE: production_records

| Field | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| organization_id | UUID | FK, NOT NULL |
| import_batch_id | UUID | FK, NULL |
| production_line_id | UUID | FK, NOT NULL |
| product_id | UUID | FK, NOT NULL |
| shift_id | UUID | FK, NULL |
| production_date | DATE | NOT NULL |
| scheduled_time_minutes | NUMERIC(12,2) | NOT NULL |
| planned_downtime_minutes | NUMERIC(12,2) | NOT NULL |
| unplanned_downtime_minutes | NUMERIC(12,2) | NOT NULL |
| total_quantity | INTEGER | NOT NULL |
| good_quantity | INTEGER | NOT NULL |
| rejected_quantity | INTEGER | NOT NULL |
| ideal_cycle_time_seconds | NUMERIC(12,4) | NOT NULL |
| created_at | TIMESTAMPTZ | NOT NULL |

Derived values such as availability, performance, quality rate and OEE should not be treated as independent source-of-truth fields in this table. They should be calculated by the KPI engine.

The effective ideal cycle time must be captured for each production record or otherwise resolved from a versioned product configuration. Historical KPI results must not change merely because the current product cycle time is edited.

### TABLE: downtime_events

| Field | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| organization_id | UUID | FK, NOT NULL |
| production_record_id | UUID | FK, NOT NULL |
| downtime_category | VARCHAR(80) | NOT NULL |
| is_planned | BOOLEAN | NOT NULL |
| start_time | TIMESTAMPTZ | NOT NULL |
| end_time | TIMESTAMPTZ | NOT NULL |
| duration_minutes | NUMERIC(12,2) | NOT NULL |
| description | TEXT | NULL |
| created_at | TIMESTAMPTZ | NOT NULL |

### TABLE: quality_records

| Field | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| organization_id | UUID | FK, NOT NULL |
| production_record_id | UUID | FK, NOT NULL |
| defect_type | VARCHAR(100) | NOT NULL |
| defect_quantity | INTEGER | NOT NULL |
| inspection_date | DATE | NOT NULL |
| description | TEXT | NULL |

### TABLE: import_errors

| Field | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| import_batch_id | UUID | FK, NOT NULL |
| row_number | INTEGER | NOT NULL |
| column_name | VARCHAR(100) | NULL |
| error_code | VARCHAR(50) | NOT NULL |
| error_message | TEXT | NOT NULL |
| created_at | TIMESTAMPTZ | NOT NULL |

## 8.4 Additional Database Requirements

All organization-owned tables must contain organization_id directly or be protected through a rigorously enforced parent relationship.

Recommended indexes:

- production_records(organization_id, production_date).
- production_records(organization_id, production_line_id, production_date).
- production_records(organization_id, product_id).
- downtime_events(organization_id, production_record_id).
- quality_records(organization_id, production_record_id).
- import_batches(organization_id, uploaded_at).

Foreign keys must prevent cross-organization relationships.

The database must use UTC for timestamps. Organization time zones must be applied for reporting and display.

## 8.5 Data Warehouse Considerations

The initial release can use a normalized PostgreSQL operational schema.

The architecture should allow a future analytical layer with:

- FactProduction.
- FactDowntime.
- FactQuality.
- DimDate.
- DimProduct.
- DimProductionLine.
- DimShift.
- DimOrganization.

A star schema is recommended if reporting complexity and data volume justify it. It is not mandatory for the initial MVP.

---

# 9. TECHNICAL ARCHITECTURE

## 9.1 Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| User interface | Streamlit | Web interface |
| Backend logic | Python | Business processing |
| Database | PostgreSQL | Persistent storage |
| ORM | SQLAlchemy | Database access |
| Migrations | Alembic | Schema versioning |
| Data processing | Pandas | Data cleaning |
| Visualization | Plotly | Interactive charts |
| Validation | Pydantic | Input validation |
| Testing | Pytest | Automated tests |
| Export | ReportLab / openpyxl | PDF and Excel |
| Authentication | OIDC-compatible provider | Identity management |
| Version control | Git / GitHub | Source management |
| Deployment | Docker | Reproducible deployment |

## 9.2 Architectural Principles

- Modular monolith.
- Separation of concerns.
- Reusable business logic.
- Centralized KPI calculations.
- Tenant-aware database access.
- Explicit validation.
- Transactional imports.
- Testable components.
- Configuration through environment variables.

## 9.3 Logical Architecture

Data Sources:

Excel / CSV / Future ERP Integration.

↓

Data Ingestion Layer:

File Upload → Parsing → Column Mapping → Validation.

↓

Data Processing Layer:

Normalization → Data Quality → Business Rules.

↓

Persistence Layer:

PostgreSQL → SQLAlchemy.

↓

Business Logic Layer:

Production KPI Engine → Quality Analytics → Aggregations.

↓

Presentation Layer:

Streamlit → Plotly → PDF/Excel Reporting.

## 9.4 Required Project Structure

```text
industrial-intelligence-hub/
│
├── app/
│   ├── main.py
│   ├── pages/
│   │   ├── 01_overview.py
│   │   ├── 02_production.py
│   │   ├── 03_quality.py
│   │   ├── 04_data_import.py
│   │   ├── 05_import_history.py
│   │   └── 06_settings.py
│   │
│   ├── components/
│   │   ├── sidebar.py
│   │   ├── kpi_cards.py
│   │   ├── filters.py
│   │   └── charts.py
│   │
│   └── assets/
│
├── src/
│   ├── auth/
│   │   ├── authentication.py
│   │   └── permissions.py
│   │
│   ├── database/
│   │   ├── connection.py
│   │   ├── models.py
│   │   └── repositories/
│   │
│   ├── ingestion/
│   │   ├── file_parser.py
│   │   ├── column_mapping.py
│   │   ├── validation.py
│   │   └── import_service.py
│   │
│   ├── cleaning/
│   │   ├── normalization.py
│   │   └── quality_checks.py
│   │
│   ├── kpi_engine/
│   │   ├── production.py
│   │   ├── quality.py
│   │   └── aggregation.py
│   │
│   ├── analytics/
│   │   ├── production_analytics.py
│   │   └── pareto.py
│   │
│   ├── reporting/
│   │   ├── pdf_export.py
│   │   └── excel_export.py
│   │
│   ├── services/
│   └── config/
│
├── database/
│   ├── migrations/
│   └── seed/
│
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── security/
│   └── fixtures/
│
├── sample_data/
│
├── docs/
│   ├── SRS.md
│   ├── ARCHITECTURE.md
│   ├── DATABASE.md
│   └── KPI_DEFINITIONS.md
│
├── .env.example
├── .gitignore
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── alembic.ini
└── README.md
```

This is the target structure. It may be created progressively, but business logic must remain outside Streamlit page files.

---

# 10. USER INTERFACE SPECIFICATIONS

## 10.1 General Interface Requirements

The interface must be:

- Professional.
- Responsive.
- Consistent.
- Simple to navigate.
- Suitable for industrial management.
- Available in French initially.

English localization should be supported by an architecture that avoids hardcoded interface strings.

Suggested design direction:

- Dark navy sidebar.
- White or light-gray content area.
- Neutral background.
- Green for positive indicators.
- Orange for warnings.
- Red for critical indicators.
- Consistent typography.
- Minimal decorative elements.

## 10.2 Screen 1 — Login

Route: `/login` (logical route).

Components:
- Product logo.
- Email or identity-provider authentication.
- Password or secure provider authentication.
- Login button.
- Authentication error messages.

Acceptance:
- Unauthorized users cannot access protected pages.
- Expired sessions require reauthentication.

## 10.3 Screen 2 — Overview Dashboard

Purpose: Provide a summary of industrial performance.

Header:
- Organization name.
- Selected production site, if configured.
- Date filter.
- Production-line filter.

KPI cards:
- Total Production.
- Good Production.
- Rejected Production.
- Availability.
- Performance.
- Quality Rate.
- OEE/TRS.

Charts:
- Production evolution.
- OEE evolution.
- Production by line.
- Downtime by category.
- Quality trend.

The overview must distinguish unavailable KPI values from zero.

## 10.4 Screen 3 — Production Analytics

Purpose: Detailed production performance analysis.

Filters:
- Date range.
- Production line.
- Product.
- Shift.

KPI cards:
- Planned Production Time.
- Operating Time.
- Total Production.
- Availability.
- Performance.
- OEE.

Charts:
- Production versus target.
- OEE evolution.
- Availability versus performance versus quality.
- Downtime Pareto.
- Performance by production line.

Detailed table:
- Production date.
- Line.
- Product.
- Shift.
- Planned time.
- Operating time.
- Production quantity.
- Rejected quantity.
- OEE.

## 10.5 Screen 4 — Quality Analytics

KPI cards:
- Total Production.
- Good Quantity.
- Rejected Quantity.
- Rejection Rate.

Charts:
- Defects by category.
- Pareto analysis.
- Defect evolution.
- Rejection rate by production line.

The interface must clearly explain whether defect quantities represent unique rejected units or defect occurrences.

## 10.6 Screen 5 — Data Import

Components:

1. Import-type selection.
2. File upload.
3. File preview.
4. Column mapping.
5. Validation summary.
6. Error table.
7. Import confirmation.

Validation summary:
- Total rows.
- Valid rows.
- Invalid rows.
- Duplicate rows.
- Missing required values.

Import confirmation must display a clear warning if records will be added to historical data.

## 10.7 Screen 6 — Import History

Table columns:
- Filename.
- Import type.
- Upload date.
- Uploaded by.
- Total rows.
- Accepted rows.
- Rejected rows.
- Status.

Statuses:
- Pending.
- Validating.
- Ready for confirmation.
- Completed.
- Failed.
- Cancelled.

## 10.8 Screen 7 — Settings

Organization settings:
- Organization information.
- Time zone.
- Production-line management.
- Product management.
- User management.
- Default production parameters.

Production settings:
- Production time policies.
- Downtime classifications.
- Default KPI display preferences.

---

# 11. DATA IMPORT AND VALIDATION SPECIFICATIONS

## 11.1 Standard Production Import Template

The application must provide a downloadable example template.

Required fields:

| Field | Type | Required |
|---|---|---|
| production_date | Date | Yes |
| production_line_code | String | Yes |
| product_code | String | Yes |
| scheduled_time_minutes | Decimal | Yes |
| planned_downtime_minutes | Decimal | Yes |
| unplanned_downtime_minutes | Decimal | Yes |
| total_quantity | Integer | Yes |
| good_quantity | Integer | Yes |
| rejected_quantity | Integer | Yes |
| ideal_cycle_time_seconds | Decimal | Yes |
| shift_code | String | No |

Optional fields must not be confused with missing required fields.

## 11.2 Import Processing Pipeline

Step 1: Receive the uploaded file.

Step 2: Validate extension, file size and readability.

Step 3: Calculate file fingerprint.

Step 4: Parse the file.

Step 5: Detect column names and types.

Step 6: Apply column mappings.

Step 7: Normalize date, numeric and text values.

Step 8: Validate business rules.

Step 9: Generate an import preview.

Step 10: Wait for user confirmation.

Step 11: Store import metadata.

Step 12: Commit valid records transactionally.

Step 13: Store rejected-row errors.

Step 14: Generate an import summary.

## 11.3 Import Error Codes

| Code | Description |
|---|---|
| E001 | Missing required column |
| E002 | Invalid date |
| E003 | Invalid numeric value |
| E004 | Negative quantity |
| E005 | Unknown production line |
| E006 | Unknown product |
| E007 | Inconsistent quantities |
| E008 | Invalid production time |
| E009 | Duplicate business record |
| E010 | Unsupported file format |

The user must receive an understandable explanation rather than only an internal error code.

## 11.4 Transaction Requirements

Imports must be atomic at the import-batch level.

A failed transaction must not create partially imported operational records.

The platform must distinguish:
- File validation failure.
- Row-level validation failure.
- Database transaction failure.
- Duplicate file detection.

The default import policy is strict: if any invalid row exists, the user must correct the file or explicitly choose an authorized partial-import mode. Partial imports must be recorded and clearly identified.

---

# 12. SECURITY AND MULTI-TENANCY

Security is a mandatory product requirement, not a future enhancement.

## 12.1 Tenant Isolation

Each organization must have an independent logical data space.

Every organization-owned record must be associated with organization_id.

Every application query must be scoped to the authenticated organization.

A user must never be able to access another organization's data by manipulating:
- URL parameters.
- Form values.
- Query filters.
- API payloads.
- Record identifiers.

## 12.2 Database Security

Use PostgreSQL Row-Level Security (RLS) for organization-owned data.

Recommended controls:
- Tenant context set within each database transaction.
- RLS policies on all tenant-owned tables.
- Composite foreign keys where appropriate.
- No direct database access from the browser.
- Restricted database credentials.
- Separate migration and application database roles.

Application authorization and database RLS must complement each other.

Connection pooling must not allow a tenant context to leak between requests.

## 12.3 Authentication

Production authentication should use an OIDC-compatible identity provider.

The application must:
- Validate authenticated identities.
- Resolve organization memberships.
- Verify roles before performing actions.
- Handle expired sessions.
- Prevent unauthorized account access.

A development-only authentication mock may be used locally. It must not be enabled in production.

## 12.4 Data Protection

Mandatory controls:
- HTTPS in production.
- Secure secrets management.
- Passwords never stored in plaintext.
- Uploaded files validated before processing.
- File names sanitized.
- File size limits enforced.
- SQL queries parameterized.
- Sensitive values excluded from application logs.
- Database backups.
- Controlled access to exported reports.

## 12.5 Auditability

Important actions should be traceable:
- Login.
- Data import.
- Import confirmation.
- Import cancellation.
- Data deletion.
- User permission changes.
- Organization configuration changes.

An audit log should record the actor, organization, action, timestamp and relevant resource identifier.

---

# 13. NON-FUNCTIONAL REQUIREMENTS

## 13.1 Performance

NFR-001: The dashboard should load within 5 seconds for the reference dataset under documented test conditions.

NFR-002: The application must support at least 100,000 production records in the initial benchmark.

NFR-003: Heavy data operations must not unnecessarily block the interface.

NFR-004: Database indexes must support common organization/date/line filters.

NFR-005: Repeated KPI queries should use efficient aggregation and caching where appropriate.

## 13.2 Reliability

NFR-006: Failed imports must not corrupt existing data.

NFR-007: Application errors must be logged without exposing confidential information.

NFR-008: Database operations must use transactions where consistency requires them.

NFR-009: Backup and recovery procedures must be documented.

## 13.3 Maintainability

NFR-010: The application must follow modular architecture.

NFR-011: Functions should have clear responsibilities.

NFR-012: Business rules must be documented.

NFR-013: Configuration must be externalized.

NFR-014: Database changes must use migrations.

NFR-015: Automated tests must cover critical calculations and permissions.

## 13.4 Scalability

NFR-016: The database design must support multiple organizations.

NFR-017: New analytics modules must be addable without rewriting existing modules.

NFR-018: The application should support future API integration.

NFR-019: Data ingestion must be designed to accommodate larger files in future versions.

## 13.5 Usability

NFR-020: Interface language is French in V1.

NFR-021: KPI labels must be understandable to industrial users.

NFR-022: Every KPI must have a documented definition.

NFR-023: Data validation errors must be understandable.

NFR-024: Filters must behave consistently across dashboards.

## 13.6 Compatibility

NFR-025: The application must work on current versions of Chrome, Edge and Firefox.

NFR-026: The interface must adapt to desktop and tablet screen sizes.

NFR-027: CSV and XLSX files must be supported.

## 13.7 Data Integrity

NFR-028: Database constraints must enforce essential data consistency.

NFR-029: Historical KPI calculations must use the correct historical production parameters.

NFR-030: KPI values must be reproducible from the underlying source data.

---

# 14. REPORTING AND EXPORT SPECIFICATIONS

## 14.1 PDF Report

The report must include:

1. Organization name.
2. Report title.
3. Reporting period.
4. Applied filters.
5. KPI summary.
6. Production trend.
7. OEE evolution.
8. Downtime analysis.
9. Quality analysis.
10. Report generation date.

PDF layout must be professional and suitable for management presentations.

## 14.2 Excel Export

The Excel workbook should contain:

Sheet 1: Summary.

Sheet 2: Production Records.

Sheet 3: Downtime Analysis.

Sheet 4: Quality Records.

Sheet 5: KPI Definitions.

All exported data must respect organization and role permissions.

The export must not contain data belonging to another organization.

---

# 15. TESTING AND QUALITY ASSURANCE

## 15.1 Testing Strategy

Four testing levels are required.

### Unit Testing

Test individual components:
- KPI formulas.
- Data validation.
- Date normalization.
- Data cleaning.
- Aggregation logic.
- Permission checks.

### Integration Testing

Test:
- PostgreSQL connectivity.
- SQLAlchemy models.
- Import transactions.
- Data retrieval.
- Tenant isolation.
- PDF and Excel exports.

### End-to-End Testing

Test complete user journeys:
- Login.
- Upload file.
- Validate data.
- Confirm import.
- View dashboard.
- Export report.

### Security Testing

Test:
- Unauthorized access.
- Cross-tenant data access.
- Role escalation.
- SQL injection protections.
- File upload validation.
- Session handling.

## 15.2 Mandatory KPI Test Cases

**Test Case 1 — Normal Production**

Inputs:
- Planned Production Time: 420 minutes.
- Unplanned Downtime: 60 minutes.
- Operating Time: 360 minutes.
- Ideal Cycle Time: 30 seconds.
- Total Production: 600 units.
- Good Production: 570 units.

Expected:
- Availability: 85.7143%.
- Performance: 83.3333%.
- Quality: 95%.
- OEE: approximately 67.8571%.

**Test Case 2 — No Downtime**

Inputs:
- Planned Production Time: 480 minutes.
- Unplanned Downtime: 0 minutes.
- Operating Time: 480 minutes.

Expected:
- Availability: 100%.

Other KPI values depend on production and cycle time.

**Test Case 3 — Zero Planned Time**

Inputs:
- Planned Production Time: 0.

Expected:
- Availability: NULL.
- OEE: NULL.
- Dashboard displays N/A.

**Test Case 4 — Zero Operating Time**

Inputs:
- Planned Production Time: 480 minutes.
- Unplanned Downtime: 480 minutes.

Expected:
- Availability: 0%.
- Performance: NULL.
- OEE: NULL.

**Test Case 5 — Performance Above 100%**

Inputs:
- Operating Time: 100 minutes.
- Ideal Production Time: 110 minutes.

Expected:
- Performance: 110%.
- Anomaly warning is generated.
- Value is not silently capped.

**Test Case 6 — Incorrect Quantity Reconciliation**

Inputs:
- Total Quantity: 100.
- Good Quantity: 90.
- Rejected Quantity: 20.

Expected:
- Record is rejected because good + rejected exceeds total.

**Test Case 7 — Aggregation**

Create two production records with different operating times and production quantities.

Expected:
- Period KPIs must be calculated using summed numerators and denominators.
- The simple arithmetic average of individual percentages must not be used.

## 15.3 Test Coverage

Recommended initial targets:

- KPI engine: at least 95% line coverage.
- Import validation: at least 90% line coverage.
- Authorization and tenant isolation: all critical permission scenarios tested.
- Overall critical business logic: at least 85% line coverage.

Coverage percentages alone do not guarantee test quality. Tests must cover meaningful business cases.

---

# 16. ACCEPTANCE CRITERIA

The V1 release will be considered ready for pilot use when all mandatory criteria below are satisfied.

| ID | Acceptance criterion | Priority |
|---|---|---|
| AC-001 | User can authenticate securely | MUST |
| AC-002 | Organization data is isolated | MUST |
| AC-003 | CSV upload works | MUST |
| AC-004 | XLSX upload works | MUST |
| AC-005 | File preview is displayed | MUST |
| AC-006 | Required columns are validated | MUST |
| AC-007 | Invalid rows are explained | MUST |
| AC-008 | Import is transactional | MUST |
| AC-009 | Import history is available | MUST |
| AC-010 | TRS is calculated correctly | MUST |
| AC-011 | KPI aggregation is correct | MUST |
| AC-012 | Downtime Pareto works | MUST |
| AC-013 | Quality analysis works | MUST |
| AC-014 | Dashboard filters work | MUST |
| AC-015 | PDF export works | MUST |
| AC-016 | Excel export works | MUST |
| AC-017 | Critical unit tests pass | MUST |
| AC-018 | Cross-tenant security tests pass | MUST |
| AC-019 | Database migrations work | MUST |
| AC-020 | Deployment instructions are documented | MUST |

No release should be considered production-ready if a critical security, tenant isolation or KPI correctness test fails.

---

# 17. DEPLOYMENT AND DEVOPS

## 17.1 Development Environment

Required software:

- Python 3.12 or a compatible supported version.
- PostgreSQL 16 or a compatible supported version.
- Git.
- VS Code.
- Docker Desktop.
- GitHub Copilot.

Use pinned dependencies in requirements.txt or a lock file.

## 17.2 Environment Variables

The application must use environment variables for configuration.

Example `.env.example`:

```env
APP_ENV=development
APP_NAME=Industrial Intelligence Hub

DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/iih

AUTH_MODE=development
OIDC_ISSUER_URL=
OIDC_CLIENT_ID=
OIDC_CLIENT_SECRET=

MAX_UPLOAD_SIZE_MB=20
DEFAULT_TIMEZONE=UTC

LOG_LEVEL=INFO
```

Actual secrets must never be committed to GitHub.

## 17.3 Local Development

Expected startup procedure:

1. Clone the repository.
2. Create a Python virtual environment.
3. Install dependencies.
4. Configure environment variables.
5. Start PostgreSQL.
6. Apply Alembic migrations.
7. Load development seed data.
8. Start the Streamlit application.

Example commands:

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

pip install -r requirements.txt

alembic upgrade head

streamlit run app/main.py
```

## 17.4 CI/CD

GitHub Actions should execute:

- Python linting.
- Static type checks where configured.
- Unit tests.
- Integration tests.
- Security dependency checks.
- Build validation.

Deployment must occur only after mandatory checks pass.

## 17.5 Deployment Environments

Three environments are recommended:

- Development.
- Staging.
- Production.

Development and staging must use synthetic or authorized test data.

Production secrets and databases must be isolated from development.

---

# 18. DEVELOPMENT ROADMAP

The following roadmap assumes one primary developer working approximately 10–12 hours per week with AI coding assistance.

Actual duration may vary according to development experience, debugging and integration complexity.

## Sprint 0 — Project Foundation

Duration: Week 1.

Deliverables:
- Repository.
- Project structure.
- SRS.
- Technical architecture.
- Database design.
- Development environment.

## Sprint 1 — Database and Security Foundation

Duration: Week 2.

Deliverables:
- PostgreSQL setup.
- SQLAlchemy models.
- Alembic migrations.
- Organization and membership models.
- Tenant-aware database access.

## Sprint 2 — Data Ingestion

Duration: Weeks 3–4.

Deliverables:
- CSV parser.
- XLSX parser.
- Column mapping.
- Validation engine.
- Import batches.
- Error reporting.

## Sprint 3 — KPI Engine

Duration: Week 5.

Deliverables:
- Availability calculation.
- Performance calculation.
- Quality calculation.
- OEE calculation.
- Aggregation engine.
- Unit tests.

## Sprint 4 — Analytics Interface

Duration: Week 6.

Deliverables:
- Overview dashboard.
- Production analytics.
- Quality analytics.
- Interactive charts.
- Filters.

## Sprint 5 — Reporting and History

Duration: Week 7.

Deliverables:
- PDF export.
- Excel export.
- Import history.
- Audit trail.

## Sprint 6 — Security and Validation

Duration: Week 8.

Deliverables:
- Role permissions.
- Tenant isolation.
- Integration tests.
- Security tests.
- Performance tests.

## Sprint 7 — Deployment and Pilot

Duration: Weeks 9–10.

Deliverables:
- Docker configuration.
- Staging deployment.
- User documentation.
- Pilot dataset.
- Product demonstration.
- Feedback collection.

---

# 19. OUT-OF-SCOPE FEATURES

The following must remain outside V1 to prevent scope expansion.

| Feature | Planned version |
|---|---|
| Predictive Maintenance | V2 |
| AI Business Assistant | V2 |
| Advanced forecasting | V2 |
| ERP/SAP connectors | V2/V3 |
| IoT real-time ingestion | V3 |
| Machine learning anomaly detection | V2 |
| Subscription billing automation | V2 |
| Native mobile app | Future |
| Advanced multi-site consolidation | V2 |
| Automated corrective-action workflows | V2 |

The initial goal is to deliver a reliable and commercially demonstrable industrial analytics product, not an entire manufacturing execution system.

---

# 20. ASSUMPTIONS, CONSTRAINTS AND OPEN DECISIONS

## 20.1 Assumptions

A-001: Initial customers have Excel or CSV production data.

A-002: Each production record represents a defined production period, product, line and shift.

A-003: Production data can be standardized using an import template.

A-004: Ideal cycle time is available for each production record or can be obtained from a versioned product configuration.

A-005: The customer can identify planned and unplanned production time.

A-006: The initial application will be deployed as a web application.

A-007: French is the primary interface language.

## 20.2 Constraints

C-001: Development is performed by a small team or a single developer with AI assistance.

C-002: Initial infrastructure and operating costs must remain limited.

C-003: The MVP must not require specialized industrial hardware.

C-004: All official KPI calculations must remain reproducible.

C-005: The platform must be able to operate without a generative AI API.

## 20.3 Open Decisions Requiring Validation

Before commercial deployment, confirm:

1. Whether the first customer operates with one or multiple production lines.
2. Whether production records are daily, per shift or per work order.
3. Whether downtime is already recorded in Excel.
4. Whether the company distinguishes planned and unplanned changeovers.
5. Whether defect quantities represent rejected units or defect occurrences.
6. Whether reports need to follow an existing company template.
7. Whether the customer requires cloud hosting or private infrastructure.

These decisions affect data mapping and KPI interpretation.

---

# 21. DEVELOPMENT INSTRUCTIONS FOR AI CODING AGENTS

This section is specifically designed for Gemini Hydrogen and GitHub Copilot.

## 21.1 General Development Rules

Both AI agents must follow these rules:

1. Treat this SRS as the authoritative product specification.
2. Do not invent additional business requirements.
3. Do not change KPI formulas without explicit approval.
4. Do not mix UI code with business logic.
5. Do not bypass data validation.
6. Do not expose confidential information.
7. Do not create production credentials in source files.
8. Do not use hardcoded organization IDs.
9. Do not implement cross-tenant database queries.
10. Do not mark a feature complete without testing it.

## 21.2 Responsibilities of Gemini Hydrogen

Gemini Hydrogen should primarily act as:

**Software Architect and Technical Reviewer.**

Responsibilities:

- Analyze the SRS.
- Translate requirements into technical tasks.
- Review the database design.
- Validate business rules.
- Identify architectural inconsistencies.
- Review code generated by Copilot.
- Design test scenarios.
- Explain technical trade-offs.
- Maintain documentation.

Gemini must not silently modify the product scope.

## 21.3 Responsibilities of GitHub Copilot

GitHub Copilot should primarily act as:

**Implementation and Development Assistant.**

Responsibilities:

- Generate Python modules.
- Implement SQLAlchemy models.
- Develop import pipelines.
- Implement KPI functions.
- Create Streamlit pages.
- Write unit tests.
- Fix errors.
- Refactor code.
- Maintain project documentation.

Copilot must inspect the existing codebase before modifying files.

## 21.4 Mandatory Development Workflow

For each feature:

**Step 1 — Specification**

Gemini analyzes the relevant SRS requirements and produces a detailed implementation task.

**Step 2 — Implementation**

Copilot implements the task in the relevant files.

**Step 3 — Testing**

Copilot generates and executes the tests.

**Step 4 — Technical Review**

Gemini reviews the implementation against the requirements.

**Step 5 — Approval**

The developer verifies the implementation and commits the changes.

No feature should be considered complete merely because generated code compiles.

## 21.5 Definition of Done

A feature is considered complete only when:

- Requirements are implemented.
- Business rules are respected.
- Input validation exists.
- Error handling exists.
- Tests pass.
- Security requirements are satisfied.
- Documentation is updated.
- The feature has been manually verified.

## 21.6 First Development Task

The first task must be:

**Create the technical project foundation.**

Deliverables:

1. Create the GitHub repository.
2. Create the folder structure.
3. Initialize Python dependencies.
4. Configure PostgreSQL.
5. Create SQLAlchemy base configuration.
6. Create Alembic migrations.
7. Implement the initial database models.
8. Configure Pytest.
9. Create synthetic development data.
10. Document local startup instructions.

Do not implement the dashboards before the database foundation and data model have been validated.

---

# FINAL PRODUCT DEFINITION

Industrial Intelligence Hub V1 is a modular industrial Business Intelligence application that enables SMEs to import, validate, structure and analyze production and quality data.

Its primary value is to transform fragmented industrial information into standardized and traceable performance indicators.

The initial release will focus on production performance, OEE/TRS, downtime analysis and quality reporting.

The product will follow a hybrid commercial strategy combining customized BI implementation services with a progressively standardized SaaS platform.

**V1 Product Promise:**

"Centralize your industrial data, monitor your production performance and turn operational information into actionable insights."

**End of Software Requirements Specification — Version 1.0**