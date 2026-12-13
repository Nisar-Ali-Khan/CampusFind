# CampusFind — Cloud-Based Lost & Found Management System

CampusFind is a web-based Lost & Found platform for university students. Students can report lost or found items, browse reports, and submit claims. Administrators can manage users, item reports, and claims.

> **Project status:** Deployed on Amazon EC2. Item images are stored in a private Amazon S3 bucket and displayed using time-limited presigned URLs. Amazon CloudWatch monitors EC2 CPU utilization and an email alarm is configured.

## Table of Contents
- [Features](#features)
- [Technology Stack](#technology-stack)
- [AWS Architecture](#aws-architecture)
- [Cloud Deployment](#cloud-deployment)
- [Monitoring and Alerts](#monitoring-and-alerts)
- [Screenshots and Evidence](#screenshots-and-evidence)
- [Run Locally](#run-locally)
- [Security Notes](#security-notes)

## Features
- Student registration and login
- Lost and found item reporting with image upload
- Browse and search item reports
- Submit and manage item claims
- Student dashboard and profile
- Admin dashboard and management of users, items, and claims
- Private image storage in Amazon S3
- CPU monitoring and email alerts through CloudWatch and SNS

## Technology Stack
| Layer | Technology |
|---|---|
| Backend | Python, Flask |
| Frontend | HTML, CSS, Bootstrap, Jinja templates |
| Database | MariaDB |
| Web server / application server | Nginx / Gunicorn |
| Compute | Amazon EC2 (Amazon Linux 2023) |
| Object storage | Amazon S3 |
| Access control | IAM Role |
| Monitoring | Amazon CloudWatch |
| Notifications | Amazon SNS (email subscription) |

## AWS Architecture

```mermaid
flowchart LR
    U[Students and Admin] -->|HTTP| N[Nginx on EC2]
    N --> G[Gunicorn]
    G --> F[Flask CampusFind]
    F <--> DB[(MariaDB: users, items, claims)]
    F -->|IAM role credentials| S3[(Private Amazon S3 bucket: item images)]
    F -->|Presigned image URL| U
    CW[Amazon CloudWatch] -->|Monitors CPUUtilization| EC2[CampusFind EC2 instance]
    CW --> A[CPU alarm: greater than 80% for 5 minutes]
    A --> SNS[Amazon SNS email notification]
```

### AWS resources used
- **EC2 instance:** `CampusFind-Server` (`t3.micro`, `us-east-1`)
- **Application:** Flask served by Gunicorn behind Nginx
- **Database:** MariaDB on the EC2 host; database name `campusfind`
- **S3 bucket:** `campusfind-images-nisar-2026` (keep Block Public Access enabled)
- **IAM role:** `CampusFind-EC2-S3-Role` (allows the EC2 application to access the project bucket)
- **CloudWatch alarm:** `CampusFind-High-CPU-Alarm`
- **Alarm condition:** `CPUUtilization > 80` for 1 datapoint within 5 minutes
- **Notification:** SNS email subscription (confirmed)

## Cloud Deployment
1. Launch an Amazon Linux 2023 EC2 instance.
2. Configure the security group for web access (HTTP/HTTPS as required) and restricted SSH access.
3. Install Python, Git, MariaDB, Nginx, and application dependencies.
4. Deploy the Flask application from the GitHub repository.
5. Configure MariaDB and import the `campusfind` database.
6. Run the Flask application with Gunicorn using a systemd service.
7. Configure Nginx as a reverse proxy to Gunicorn on `127.0.0.1:8000`.
8. Attach the `CampusFind-EC2-S3-Role` IAM role to the EC2 instance.
9. Configure the application to upload item images to the private S3 bucket.
10. Use presigned URLs to display private S3 images in the web application.

## Monitoring and Alerts
Amazon CloudWatch is configured to monitor the EC2 `CPUUtilization` metric.

- Alarm name: `CampusFind-High-CPU-Alarm`
- Threshold: CPU utilization greater than 80%
- Evaluation: 1 datapoint within 5 minutes
- Action: Send an email notification using Amazon SNS
- Verified state in the captured evidence: **OK**

The alarm being in `OK` state means the metric was below the configured threshold at the time of the screenshot. It does not mean the server is under high CPU load.

## Screenshots and Evidence

The following figures document the actual development, application, AWS deployment, storage, and monitoring steps. Each caption explains what is visible and why the screenshot is included.

### Figure 1. Development environment version check

![Figure 1: Development environment version check](docs/images/image-01.png)

**Figure 1.** The terminal displays the installed Python, Git, and MySQL Server versions used to prepare the development environment.

### Figure 2. MySQL command-line login

![Figure 2: MySQL command-line login](docs/images/image-02.png)

**Figure 2.** The MySQL command-line client is opened to begin database setup.

### Figure 3. CampusFind database creation

![Figure 3: CampusFind database creation](docs/images/image-03.png)

**Figure 3.** The SQL command creates the `campusfind` database for the application.

### Figure 4. Database table creation

![Figure 4: Database table creation](docs/images/image-04.png)

**Figure 4.** The SQL statements define the users, items, and claims tables and their relationships.

### Figure 5. Database table verification

![Figure 5: Database table verification](docs/images/image-05.png)

**Figure 5.** The `SHOW TABLES` command confirms that the three CampusFind tables exist.

### Figure 6. Flask dependencies installation

![Figure 6: Flask dependencies installation](docs/images/image-06.png)

**Figure 6.** The terminal shows installation of the Python packages required by the Flask application.

### Figure 7. CampusFind source code in Visual Studio Code

![Figure 7: CampusFind source code in Visual Studio Code](docs/images/image-07.png)

**Figure 7.** The project is open in Visual Studio Code, showing the application source and project files.

### Figure 8. CampusFind application development view

![Figure 8: CampusFind application development view](docs/images/image-08.png)

**Figure 8.** The editor and terminal show the Flask project during implementation and local testing.

### Figure 9. Student registration page

![Figure 9: Student registration page](docs/images/image-09.png)

**Figure 9.** The registration form allows a new student to create a CampusFind account.

### Figure 10. User login page

![Figure 10: User login page](docs/images/image-10.png)

**Figure 10.** The login form allows registered users to sign in to CampusFind.

### Figure 11. Student dashboard

![Figure 11: Student dashboard](docs/images/image-11.png)

**Figure 11.** The student dashboard provides navigation to item reporting, browsing, and account activities.

### Figure 12. Administrator dashboard

![Figure 12: Administrator dashboard](docs/images/image-12.png)

**Figure 12.** The administrator dashboard displays management options and an overview of platform records.

### Figure 13. Item and claim management view

![Figure 13: Item and claim management view](docs/images/image-13.png)

**Figure 13.** The management table presents records and their current statuses for administrative review.

### Figure 14. Report an item form

![Figure 14: Report an item form](docs/images/image-14.png)

**Figure 14.** The report form collects the item title, description, category, location, type, and related details.

### Figure 15. Lost or found item submission form

![Figure 15: Lost or found item submission form](docs/images/image-15.png)

**Figure 15.** The item reporting interface provides fields for submitting a lost or found item report.

### Figure 16. Admin item management page

![Figure 16: Admin item management page](docs/images/image-16.png)

**Figure 16.** The administrator can review item reports and access available management actions.

### Figure 17. Administrative records view

![Figure 17: Administrative records view](docs/images/image-17.png)

**Figure 17.** The screenshot shows an administrative table used to inspect application records.

### Figure 18. Student profile page

![Figure 18: Student profile page](docs/images/image-18.png)

**Figure 18.** The profile page displays account information and profile-related actions.

### Figure 19. Local application request log

![Figure 19: Local application request log](docs/images/image-19.png)

**Figure 19.** The terminal displays application requests and responses during local testing.

### Figure 20. AWS console and service setup

![Figure 20: AWS console and service setup](docs/images/image-20.png)

**Figure 20.** The AWS console is open during the configuration of cloud resources for CampusFind.

### Figure 21. AWS resource configuration

![Figure 21: AWS resource configuration](docs/images/image-21.png)

**Figure 21.** The console shows configuration fields for the cloud resource being prepared.

### Figure 22. AWS deployment configuration

![Figure 22: AWS deployment configuration](docs/images/image-22.png)

**Figure 22.** The screenshot records the next stage of configuring the AWS environment.

### Figure 23. EC2 instance metrics selection

![Figure 23: EC2 instance metrics selection](docs/images/image-23.png)

**Figure 23.** CloudWatch lists EC2 per-instance metrics for the CampusFind server.

### Figure 24. EC2 terminal and server information

![Figure 24: EC2 terminal and server information](docs/images/image-24.png)

**Figure 24.** The terminal shows commands and output used to inspect the EC2 environment.

### Figure 25. EC2 application deployment commands

![Figure 25: EC2 application deployment commands](docs/images/image-25.png)

**Figure 25.** The terminal records application deployment and server configuration commands.

### Figure 26. EC2 instance connection

![Figure 26: EC2 instance connection](docs/images/image-26.png)

**Figure 26.** The screenshot shows a connected EC2 terminal session used to administer the instance.

### Figure 27. Application service configuration

![Figure 27: Application service configuration](docs/images/image-27.png)

**Figure 27.** The terminal shows service setup and application configuration on the EC2 host.

### Figure 28. Server package and dependency setup

![Figure 28: Server package and dependency setup](docs/images/image-28.png)

**Figure 28.** The terminal output records installation or verification of required server packages.

### Figure 29. Application server setup

![Figure 29: Application server setup](docs/images/image-29.png)

**Figure 29.** The terminal shows commands used to configure and run the CampusFind application server.

### Figure 30. Nginx and application service checks

![Figure 30: Nginx and application service checks](docs/images/image-30.png)

**Figure 30.** The terminal displays checks related to the web server and application service.

### Figure 31. EC2 deployment verification

![Figure 31: EC2 deployment verification](docs/images/image-31.png)

**Figure 31.** The terminal shows deployment verification commands and their output.

### Figure 32. CampusFind live website

![Figure 32: CampusFind live website](docs/images/image-32.png)

**Figure 32.** The deployed CampusFind homepage is opened in a web browser on the EC2 public address.

### Figure 33. AWS S3 and IAM configuration

![Figure 33: AWS S3 and IAM configuration](docs/images/image-33.png)

**Figure 33.** The AWS console shows the storage and access configuration used for CampusFind image storage.

### Figure 34. Amazon S3 bucket configuration

![Figure 34: Amazon S3 bucket configuration](docs/images/image-34.png)

**Figure 34.** The S3 console displays the CampusFind bucket and its configuration.

### Figure 35. S3 bucket access and security settings

![Figure 35: S3 bucket access and security settings](docs/images/image-35.png)

**Figure 35.** The screenshot shows S3 access or security settings used to keep uploaded images private.

### Figure 36. S3 object storage verification

![Figure 36: S3 object storage verification](docs/images/image-36.png)

**Figure 36.** The S3 console displays objects stored for the CampusFind application.

### Figure 37. EC2 IAM role configuration

![Figure 37: EC2 IAM role configuration](docs/images/image-37.png)

**Figure 37.** The IAM console shows the role or permissions associated with the EC2 instance.

### Figure 38. IAM policy details

![Figure 38: IAM policy details](docs/images/image-38.png)

**Figure 38.** The policy view displays permissions used by the EC2 role to access the CampusFind S3 bucket.

### Figure 39. S3 bucket object listing

![Figure 39: S3 bucket object listing](docs/images/image-39.png)

**Figure 39.** The S3 console lists the stored project objects and their metadata.

### Figure 40. CloudWatch CPU utilization metric

![Figure 40: CloudWatch CPU utilization metric](docs/images/image-40.png)

**Figure 40.** CloudWatch displays the CPUUtilization graph for the CampusFind EC2 instance.

### Figure 41. CloudWatch alarm configuration

![Figure 41: CloudWatch alarm configuration](docs/images/image-41.png)

**Figure 41.** The alarm setup screen defines the CPU threshold and evaluation period.

### Figure 42. SNS email notification setup

![Figure 42: SNS email notification setup](docs/images/image-42.png)

**Figure 42.** The notification configuration selects or creates an SNS topic for alarm messages.

### Figure 43. CloudWatch alarm creation confirmation

![Figure 43: CloudWatch alarm creation confirmation](docs/images/image-43.png)

**Figure 43.** The AWS console confirms that the CampusFind high-CPU alarm was created successfully.

### Figure 44. CloudWatch alarm in OK state

![Figure 44: CloudWatch alarm in OK state](docs/images/image-44.png)

**Figure 44.** The alarm detail page shows the CPU metric below the configured threshold and the alarm in OK state.
## Run Locally

1. Install Python and MariaDB/MySQL.
2. Clone the repository:
   ```bash
   git clone https://github.com/Nisar-Ali-Khan/CampusFind.git
   cd CampusFind
   ```
3. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   # Windows PowerShell
   .\venv\Scripts\Activate.ps1
   # Linux/macOS
   source venv/bin/activate
   ```
4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
5. Create the `campusfind` database and configure the environment variables in a local `.env` file. Use your own local database credentials and a strong Flask secret key.
6. Run the application:
   ```bash
   python app.py
   ```

## Security Notes
- Do not commit `.env`, database dumps, private keys, access keys, passwords, or uploaded user files.
- Keep the S3 bucket private and keep Block Public Access enabled.
- The EC2 application should use its attached IAM role; do not store long-lived AWS access keys in the source code or repository.
- Presigned URLs expire after their configured lifetime and are generated when images are requested.
- Restrict SSH access to trusted IP addresses. Do not expose port 22 to the entire internet.
- The deployed site was accessed over HTTP by public IP in the supplied project evidence. Configure a domain and HTTPS before treating the site as production-ready.

## Project Repository
[CampusFind on GitHub](https://github.com/Nisar-Ali-Khan/CampusFind)

---
**Note for presentation:** Open this README on GitHub and scroll through the screenshots. GitHub renders the embedded images automatically. Keep the `docs/images/` folder in the same repository path as this README.
