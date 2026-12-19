-- Run from SQL*Plus as a PDB administrator connected to the intended PDB.
-- For a new development schema only. Assumes USERS and TEMP tablespaces.
WHENEVER SQLERROR EXIT SQL.SQLCODE
SET VERIFY OFF
SET ECHO OFF
ACCEPT portal_pass CHAR PROMPT 'New JOBPORTAL password (letters and digits only): ' HIDE
CREATE USER jobportal IDENTIFIED BY "&portal_pass"
 DEFAULT TABLESPACE users TEMPORARY TABLESPACE temp QUOTA 500M ON users;
UNDEFINE portal_pass
GRANT CREATE SESSION, CREATE TABLE, CREATE SEQUENCE, CREATE TRIGGER, CREATE PROCEDURE TO jobportal;
PROMPT Schema ready. Run Django migrations using the jobportal account.
