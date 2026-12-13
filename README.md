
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

The screenshots below were extracted from the project progress document provided for this README. They are stored in `docs/images/` so GitHub can display them directly. The original 44 images are included.

### Environment and database setup
![Project evidence 01](docs/images/image-01.png)
![Project evidence 02](docs/images/image-02.png)
![Project evidence 03](docs/images/image-03.png)
![Project evidence 04](docs/images/image-04.png)
![Project evidence 05](docs/images/image-05.png)
![Project evidence 06](docs/images/image-06.png)
![Project evidence 07](docs/images/image-07.png)
![Project evidence 08](docs/images/image-08.png)
![Project evidence 09](docs/images/image-09.png)
![Project evidence 10](docs/images/image-10.png)

### EC2 provisioning, database deployment, and application setup

![Project evidence 11](docs/images/image-11.png)
![Project evidence 12](docs/images/image-12.png)
![Project evidence 13](docs/images/image-13.png)
![Project evidence 14](docs/images/image-14.png)
![Project evidence 15](docs/images/image-15.png)
![Project evidence 16](docs/images/image-16.png)
![Project evidence 17](docs/images/image-17.png)
![Project evidence 18](docs/images/image-18.png)
![Project evidence 19](docs/images/image-19.png)
![Project evidence 20](docs/images/image-20.png)
![Project evidence 21](docs/images/image-21.png)
![Project evidence 22](docs/images/image-22.png)
![Project evidence 23](docs/images/image-23.png)
![Project evidence 24](docs/images/image-24.png)
![Project evidence 25](docs/images/image-25.png)
![Project evidence 26](docs/images/image-26.png)
![Project evidence 27](docs/images/image-27.png)
![Project evidence 28](docs/images/image-28.png)
![Project evidence 29](docs/images/image-29.png)
![Project evidence 30](docs/images/image-30.png)
![Project evidence 31](docs/images/image-31.png)
![Project evidence 32](docs/images/image-32.png)

### S3 storage, IAM role, and CloudWatch monitoring

![Project evidence 33](docs/images/image-33.png)
![Project evidence 34](docs/images/image-34.png)
![Project evidence 35](docs/images/image-35.png)
![Project evidence 36](docs/images/image-36.png)
![Project evidence 37](docs/images/image-37.png)
![Project evidence 38](docs/images/image-38.png)
![Project evidence 39](docs/images/image-39.png)
![Project evidence 40](docs/images/image-40.png)
![Project evidence 41](docs/images/image-41.png)
![Project evidence 42](docs/images/image-42.png)
![Project evidence 43](docs/images/image-43.png)
![Project evidence 44](docs/images/image-44.png)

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
