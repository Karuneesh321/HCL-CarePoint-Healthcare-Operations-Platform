
# CarePoint Healthcare – Entity Relationship Diagram

```mermaid
erDiagram
    PATIENT ||--o{ APPOINTMENT : books
    PATIENT ||--o{ VISIT : attends
    PATIENT ||--o{ ADMISSION : has
    PATIENT ||--o{ PATIENT_SOURCE_XREF : maps

    DEPARTMENT ||--o{ DOCTOR : employs
    DEPARTMENT ||--o{ APPOINTMENT : handles
    DEPARTMENT ||--o{ VISIT : handles

    DOCTOR ||--o{ APPOINTMENT : attends

    APPOINTMENT ||--o{ VISIT : generates
    VISIT ||--o{ LAB_ORDER : contains
    VISIT ||--o{ PRESCRIPTION : generates
    PRESCRIPTION ||--o{ PHARMACY_DISPENSING : fulfilled_by
    VISIT ||--o{ ADMISSION : leads_to
    VISIT ||--o{ BILL : billed_for
    BILL ||--o{ PAYMENT : receives

    PATIENT {
        int patient_key PK
        string canonical_patient_id
        string name_token
        date dob
    }

    PATIENT_SOURCE_XREF {
        int xref_id PK
        int patient_key FK
        string source_system
        string source_patient_id
    }

    DEPARTMENT {
        int department_key PK
        string department_id
        string department_name
    }

    DOCTOR {
        int doctor_key PK
        string doctor_id
        int department_key FK
    }

    APPOINTMENT {
        int appointment_key PK
        string appointment_id
        int patient_key FK
        int department_key FK
        int doctor_key FK
    }

    VISIT {
        int visit_key PK
        string visit_id
        int patient_key FK
        int appointment_key FK
        int department_key FK
    }

    LAB_ORDER {
        int lab_order_key PK
        string lab_order_id
        int visit_key FK
    }

    PRESCRIPTION {
        int prescription_key PK
        string prescription_id
        int visit_key FK
    }

    PHARMACY_DISPENSING {
        int dispense_key PK
        string dispense_id
        int prescription_key FK
    }

    ADMISSION {
        int admission_key PK
        string admission_id
        int patient_key FK
        int visit_key FK
    }

    BILL {
        int bill_key PK
        string bill_id
        int visit_key FK
    }

    PAYMENT {
        int payment_key PK
        string payment_id
        int bill_key FK
    }
```
