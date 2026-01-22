CREATE DATABASE ai_crm;
USE ai_crm;


CREATE TABLE interactions (
id INT AUTO_INCREMENT PRIMARY KEY,
hcp_name VARCHAR(255),
date VARCHAR(50),
topics VARCHAR(255),
sentiment VARCHAR(50),
materials VARCHAR(255),
summary VARCHAR(500),
followup VARCHAR(500)
);