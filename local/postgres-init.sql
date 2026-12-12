-- Um usuário e um banco por serviço, como no RDS. Senhas só para o ambiente local.
CREATE USER ngo WITH PASSWORD 'ngo';
CREATE DATABASE ngo_db OWNER ngo;

CREATE USER donation WITH PASSWORD 'donation';
CREATE DATABASE donation_db OWNER donation;
