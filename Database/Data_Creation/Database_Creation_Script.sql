CREATE DATABASE realstate_db;
GO
USE realstate_db;
GO
 
CREATE TABLE Cities (
    City_ID     INT             IDENTITY(1,1)   PRIMARY KEY,
    City_Name   VARCHAR(100)    NOT NULL,
    Country     VARCHAR(100)    NOT NULL
);
GO
 
CREATE TABLE Neighborhoods (
    Neighborhood_ID     INT             IDENTITY(1,1)   PRIMARY KEY,
    Neighborhood_Name   VARCHAR(150)    NOT NULL,
    City_ID             INT             NOT NULL    FOREIGN KEY REFERENCES Cities(City_ID),
    Avg_Price_Per_Sqm   DECIMAL(12,2),
    Demand_Score        DECIMAL(5,2),
    Is_Premium          BIT             NOT NULL DEFAULT 0
);
GO
 
CREATE TABLE Developers (
    Developer_ID    INT             IDENTITY(1,1)   PRIMARY KEY,
    City_ID         INT             NOT NULL        FOREIGN KEY REFERENCES Cities(City_ID),
    Developer_Name  VARCHAR(100)    NOT NULL,
    EST_Year        INT             NOT NULL,
    Total_Projects  INT             NOT NULL DEFAULT 0,
    Email           NVARCHAR(100)   NULL UNIQUE,
    Phone           NVARCHAR(20)    NULL
);
GO
 
CREATE TABLE Agents (
    Agent_ID                INT             IDENTITY(1,1)   PRIMARY KEY,
    Full_Name                    VARCHAR(150)    NOT NULL,
    Agency_Name             NVARCHAR(150)   NULL,
    Is_Tru_Broker           BIT             NOT NULL DEFAULT 0,
    Is_Quality_Lister       BIT             NOT NULL DEFAULT 0,
    Is_Responsive_Broker    BIT             NOT NULL DEFAULT 0,
    Total_Listings          INT             NOT NULL DEFAULT 0,
    Languages               NVARCHAR(200)   NULL,
    Years_EXP               INT             NOT NULL DEFAULT 0,
    Bayut_Agent_URL         NVARCHAR(400)   NULL UNIQUE
);
GO
 
CREATE TABLE Projects (
    Project_ID      INT             IDENTITY(1,1)   PRIMARY KEY,
    Developer_ID    INT             NOT NULL        FOREIGN KEY REFERENCES Developers(Developer_ID),
    Neighborhood_ID INT             NOT NULL        FOREIGN KEY REFERENCES Neighborhoods(Neighborhood_ID),
    Project_Name    VARCHAR(100)    NOT NULL,
    Launch_Year     INT             NULL,
    Total_Units     INT             NULL,
    Delivery_Time   DATE            NULL,
    Project_Type    VARCHAR(50)     NULL            CHECK (Project_Type IN ('Compound','Tower','Resort','City')),
    Is_Completed    BIT             NOT NULL DEFAULT 0
);
GO
 
CREATE TABLE Buyers (
    Buyer_ID            INT             IDENTITY(1,1)   PRIMARY KEY,
    Preferred_City_ID   INT             NULL            FOREIGN KEY REFERENCES Cities(City_ID),
    First_Name          VARCHAR(50)     NOT NULL,
    Last_Name           VARCHAR(50)     NOT NULL,
    Phone               VARCHAR(20)     NULL,
    Email               VARCHAR(100)    NULL,
    Nationality         VARCHAR(50)     NULL,
    Budget_Min_EGP      DECIMAL(15,2)   NULL,
    Budget_Max_EGP      DECIMAL(15,2)   NULL,
    Min_Bedrooms        INT             NULL,
    Preferred_Type      VARCHAR(50)     NULL CHECK (Preferred_Type IN ('Apartment','Villa','Studio')),
    Purpose             VARCHAR(20)     NULL CHECK (Purpose IN ('Buy','Rent')),
    Registration_Date   DATE            NOT NULL DEFAULT GETDATE()
);
GO
 
CREATE TABLE Properties (
    Property_ID         INT             IDENTITY(1,1)   PRIMARY KEY,
    City_ID             INT             NOT NULL        FOREIGN KEY REFERENCES Cities(City_ID),
    Neighborhood_ID     INT             NOT NULL        FOREIGN KEY REFERENCES Neighborhoods(Neighborhood_ID),
    Project_ID          INT             NULL            FOREIGN KEY REFERENCES Projects(Project_ID),
    Property_Type       VARCHAR(50)     NOT NULL        CHECK (Property_Type IN ('Apartment','Villa','Studio')),
    Listing_Purpose     VARCHAR(20)     NOT NULL        CHECK (Listing_Purpose IN ('Sale','Rent')),
    Listing_Status      VARCHAR(20)     NOT NULL DEFAULT 'Active'
                            CHECK (Listing_Status IN ('Active','Sold','Rented','Withdrawn')),
    Source_Platform     VARCHAR(50)     NULL,
    Bayut_Property_ID   VARCHAR(20)     NULL UNIQUE,
    Bayut_URL           NVARCHAR(300)   NULL,
    Size_Sqm            DECIMAL(8,2)    NOT NULL,
    Bedrooms            INT             NOT NULL,
    Bathrooms           INT             NOT NULL DEFAULT 1,
    Floor_No            INT             NULL,
    Is_Furnished        BIT             NOT NULL DEFAULT 0,
    Has_Parking         BIT             NOT NULL DEFAULT 0,
    Has_Pool            BIT             NOT NULL DEFAULT 0,
    Has_Gym             BIT             NOT NULL DEFAULT 0,
    Has_Security        BIT             NOT NULL DEFAULT 0,
    Has_Elevator        BIT             NOT NULL DEFAULT 0,
    Has_Balcony         BIT             NOT NULL DEFAULT 0,
    Has_Central_AC      BIT             NOT NULL DEFAULT 0,
    Price_EGP           DECIMAL(15,2)   NOT NULL,
    Price_Per_Sqm       AS (Price_EGP / NULLIF(Size_Sqm, 0)) PERSISTED,
    Down_Payment_EGP    DECIMAL(15,2)   NULL,
    Completion_Status   VARCHAR(20)     NULL CHECK (Completion_Status IN ('Ready','Off-Plan')),
    Ownership_Type      VARCHAR(20)     NULL CHECK (Ownership_Type IN ('Primary','Resale')),
    Rent_Period         VARCHAR(20)     NULL CHECK (Rent_Period IN ('Monthly','Daily','Weekly','Yearly')),
    Monthly_Rent_EGP    AS (
                            CASE Rent_Period
                                WHEN 'Daily'   THEN Price_EGP * 30
                                WHEN 'Weekly'  THEN Price_EGP * 4.33
                                WHEN 'Yearly'  THEN Price_EGP / 12
                                WHEN 'Monthly' THEN Price_EGP
                                ELSE NULL
                            END
                        ) PERSISTED,
    Listing_Date        DATE            NOT NULL DEFAULT GETDATE()
);
GO
 
CREATE TABLE Transactions (
    Transaction_ID      INT             IDENTITY(1,1)   PRIMARY KEY,
    Property_ID         INT             NOT NULL UNIQUE FOREIGN KEY REFERENCES Properties(Property_ID),
    Buyer_ID            INT             NOT NULL        FOREIGN KEY REFERENCES Buyers(Buyer_ID),
    Agent_ID            INT             NOT NULL        FOREIGN KEY REFERENCES Agents(Agent_ID),
    Transaction_Type    VARCHAR(20)     NOT NULL        CHECK (Transaction_Type IN ('Sale','Rent')),
    Agreed_Price_EGP    DECIMAL(15,2)   NOT NULL,
    Transaction_Date    DATE            NOT NULL DEFAULT GETDATE(),
    Payment_Method      VARCHAR(30)     NOT NULL        CHECK (Payment_Method IN ('Cash','Mortgage','Installment')),
    Commission_PCT      DECIMAL(4,2)    NOT NULL DEFAULT 1.50,
    Commission_EGP      AS (Agreed_Price_EGP * Commission_PCT / 100) PERSISTED,
    Pricing_VS_PCT      DECIMAL(8,2)    NULL
);
GO
 
CREATE TABLE Payment_Plan (
    Plan_ID                 INT             IDENTITY(1,1)   PRIMARY KEY,
    Transaction_ID          INT             NOT NULL UNIQUE FOREIGN KEY REFERENCES Transactions(Transaction_ID),
    Down_Payment_PCT        DECIMAL(5,2)    NOT NULL,
    Down_Payment_EGP        DECIMAL(15,2)   NULL,
    Num_Installments        INT             NOT NULL,
    Installment_Freq        VARCHAR(20)     NOT NULL DEFAULT 'Monthly',
    Annual_Interest_Rate    DECIMAL(5,2)    NOT NULL DEFAULT 0.00,
    Installment_Amount_EGP  DECIMAL(15,2)   NULL,
    Plan_Start_Date         DATE            NOT NULL,
    Plan_End_Date           DATE            NOT NULL,
    Plan_Status             VARCHAR(20)     NOT NULL DEFAULT 'Active',
    Total_Remaining_EGP     DECIMAL(15,2)   NULL
);
GO
 
CREATE TABLE Payment_Installments (
    Installment_ID  INT             IDENTITY(1,1)   PRIMARY KEY,
    Plan_ID         INT             NOT NULL        FOREIGN KEY REFERENCES Payment_Plan(Plan_ID),
    Installment_No  INT             NOT NULL,
    Due_Date        DATE            NOT NULL,
    Amount_Due_EGP  DECIMAL(12,2)   NOT NULL,
    Amount_Paid_EGP DECIMAL(12,2)   NULL,
    Paid_Date       DATE            NULL,
    Stat            VARCHAR(20)     NOT NULL DEFAULT 'Pending'
                        CHECK (Stat IN ('Pending','Paid','Overdue','Waived')),
    Late_Fee_EGP    DECIMAL(10,2)   NOT NULL DEFAULT 0.00,
    Days_Overdue        AS (
                            CASE
                                WHEN stat = 'Overdue'
                                THEN DATEDIFF(DAY, Due_Date, GETDATE())
                                ELSE 0
                            END
                        ),
);
GO
 
 
INSERT INTO Cities (City_Name, Country) VALUES
    ('Cairo',       'Egypt'),
    ('Giza',        'Egypt'),
    ('Alexandria',  'Egypt'),
    ('North Coast', 'Egypt'),
    ('Ain Sokhna',  'Egypt');
GO
 
 
INSERT INTO Neighborhoods (City_ID, Neighborhood_Name, Avg_Price_Per_Sqm, Demand_Score, Is_Premium) VALUES
    (1, 'Garden City',        38000.00, 9.2, 1),
    (1, 'Maadi',              25000.00, 8.5, 1),
    (1, 'Heliopolis',         22000.00, 8.0, 1),
    (1, 'Zamalek',            35000.00, 9.0, 1),
    (1, 'Nasr City',          15000.00, 7.0, 0),
    (1, 'New Heliopolis',     18000.00, 7.2, 0),
    (1, 'Katameya',           32000.00, 9.0, 1),
    (1, 'Downtown Cairo',     30000.00, 8.0, 1),
    (1, 'Ain Shams',          10000.00, 6.0, 0),
    (1, '1st Settlement',   30000.00, 9.1, 1),
    (1, '3rd Settlement',   26000.00, 8.7, 1),
    (1, 'South of Academy',   20000.00, 7.9, 0),
    (1, 'Rehab City',         22000.00, 8.2, 1),
    (1, 'Madinaty',           19000.00, 7.8, 0),
    (1, 'Shorouk City',       15000.00, 7.0, 0),
    (1, 'Badr City',          10000.00, 6.2, 0),
    (1, 'Obour City',           11000.00, 6.4, 0),
    (1, '5th Settlement',     28000.00, 9.0, 1),
    (1, 'Mostakbal City',     14000.00, 7.8, 0),
    (1, 'New Capital City',   16000.00, 8.5, 0),
    (2, 'Dokki',              19000.00, 7.5, 0),
    (2, 'Mohandessin',        23000.00, 8.1, 1),
    (2, 'Smart Village Area', 25000.00, 8.5, 1),
    (2, 'Dreamland Compound',  16000.00, 7.0, 0),
    (2, 'Sheikh Zayed',       20000.00, 8.2, 1),
    (2, 'Hadayek October',    12000.00, 6.5, 0),
    (2, 'Haram',              11000.00, 6.2, 0),
    (2, 'Westown Area',       21000.00, 8.0, 1),
    (2, 'Al Motamayez District',18000.00, 7.6, 1),
    (2, 'Beverly Hills',      22000.00, 8.0, 1),
    (2, 'October Gardens',    13000.00, 7.0, 0),
    (3, 'Stanley',            20000.00, 7.8, 1),
    (3, 'San Stefano',        28000.00, 8.8, 1),
    (3, 'Miami',              17000.00, 7.2, 0),
    (3, 'Agami',              14000.00, 6.8, 0),
    (3, 'Mandara',            16000.00, 7.0, 0),
    (3, 'Sidi Beshr',         15000.00, 6.9, 0),
    (3, 'Borg al-Arab',       10000.00, 6.0, 0),
    (3, 'Glim',              24000.00, 8.3, 1),
    (3, 'Smoha',             18000.00, 7.5, 0),
    (3, 'Montazah',            16000.00, 7.0, 0),
    (3, 'Loran',              26000.00, 8.5, 1),
    (3, 'Kafr Abdo',          18000.00, 7.3, 0),
    (4, 'Hacienda Bay',       45000.00, 9.5, 1),
    (4, 'Marina 1',             35000.00, 9.0, 1),
    (4, 'Marassi',            50000.00, 9.7, 1),
    (4, 'Amwaj',              32000.00, 8.8, 1),
    (4, 'Porto Marina',       28000.00, 8.5, 1),
    (4, 'Sidi Abdel Rahman',  30000.00, 8.8, 1),
    (4, 'New Alamein City',        20000.00, 8.0, 1),
    (5, 'Porto Sokhna',       25000.00, 8.3, 1),
    (5, 'Mountain View Sokhna', 22000.00, 8.0, 1),
    (5, 'Il Monte Galala',    30000.00, 8.9, 1),
    (5, 'Al Galala City',        19000.00, 7.5, 0),
    (5, 'Ein Bay',            18000.00, 7.5, 0);
GO
 
INSERT INTO Developers (City_ID, Developer_Name, EST_Year, Total_Projects, Email, Phone) VALUES
    (1, 'Tatweer Misr',              2014,  5, 'info@tatweermisr.com',         '0223456789'),  --  1
    (1, 'Palm Hills Developments',   1997, 15, 'info@palmhills.com',           '0227654321'),  --  2
    (1, 'Hassan Allam Properties',   2007,  8, 'info@hassanallam.com',         '0221234500'),  --  3
    (1, 'Amer Group',                1981, 12, 'info@amergroup.com',           '0223456702'),  --  4
    (1, 'El Attal Holding',          1977, 14, 'info@elattal.com',             '0225678904'),  --  5
    (1, 'City Edge Developments',    2017,  5, 'info@cityedge.com.eg',         '0226789005'),  --  6
    (1, 'Memaar Al Morshedy',        1983, 11, 'info@almorshedygroup.com',     '0227890106'),  --  7
    (1, 'Orascom Development Egypt', 1989, 18, 'info@orascomdh.com',           '0221234599'),  --  8
    (1, 'Wadi Degla Developments',   2005,  9, 'info@wadidegla.com',           '0225678988'),  --  9
    (1, 'Roya Developments',         2007,  8, 'info@royadev.com',             '0221234501'),  -- 10
    (1, 'Hyde Park Developments',    2007,  4, 'info@hydeparkegypt.com',       '0241234512'),  -- 11
    (1, 'Inertia',                   2007,  6, 'info@inertia.com.eg',          '0242345613'),  -- 12
    (1, 'La Vista Developments',     1991,  7, 'info@lavistadevelopments.com', '0244567815'),  -- 13
    (1, 'Talaat Mostafa Group',      1970, 20, 'info@tmg.com.eg',              '0245678916'),  -- 14
    (1, 'Emaar Misr',                2005,  8, 'info@emaarmisr.com',           '0225678901'),  -- 15
    (1, 'Mountain View',             2005, 10, 'info@mountainview.com',        '0221234567'),  -- 16
    (1, 'Al Marasem Development',    1997,  5, 'info@almarasem.com',           '0222345678'),  -- 17
    (1, 'MNHD',                      1959, 10, 'info@mnhd.com.eg',             '0222345679'),  -- 18
    (2, 'Badreldin Developments',    2001,  6, 'info@badreldin.com',           '0231234508'),  -- 19
    (2, 'Al Ahly Sabbour',           1994, 10, 'info@alahly-sabbour.com',      '0232345609'),  -- 20
    (2, 'Ora Developers',            2014,  6, 'info@ora.world',               '0238765432'),  -- 21
    (2, 'SODIC',                     1996, 12, 'info@sodic.com',               '0238901234'),  -- 22
    (3, 'Green Valley Developments', 2003,  5, 'info@greenvalleyeg.com',       '0351234518'),  -- 23
    (3, 'Pyramids Developments',     2000,  6, 'info@pyramidsdev.com',         '0352345619'),  -- 24
    (4, 'Seaview Developments',      2010,  4, 'info@seaviewdev.com',          '0461234520'),  -- 25
    (4, 'Blue Blue',                 2015,  3, 'info@bluebluedev.com',         '0462345621'),  -- 26
    (5, 'Horizon Developments',      2005,  5, 'info@horizondev.com.eg',       '0381234522'),  -- 27
    (1, 'Misr Italia Properties',    1998,  9, 'info@misritalia.com',          '0234567811'),  -- 28
    (1, 'Grand Plaza Developments',  2010,  4, 'info@grandplazadev.com',       '0221234502'),  -- 29
    (1, 'A Capital Holding',         2023,  2, 'info@acapitalholding.com',     '0221234503'),  -- 30
    (4, 'Porto Group',               1994, 10, 'info@portogroup.com',          '0461234521'),  -- 31
    (1, 'Concrete Developments',     2011,  7, 'info@concrete.com.eg',         '0224567890');  -- 32
GO
 
INSERT INTO Projects (Developer_ID, Neighborhood_ID, Project_Name, Project_Type, Launch_Year, Total_Units, Delivery_Time, Is_Completed) VALUES
    ( 9,  2,  'promenade maadi',             'Compound', 2012,   600,  '2019-06-01', 1),
    (30,  3,  'marriott residence',          'Compound', 2023,  1200,  '2025-12-01', 0),
    (18,  5,  'tag sultan',                  'Compound', 2015,  1500,  '2022-01-01', 1),
    (10,  7,  'stone park compound',         'Compound', 2007,   835,  '2015-01-01', 1),
    (20,  7,  'katameya heights compound',   'Compound', 2003,   600,  '2010-01-01', 1),
    (20,  7,  'katameya residence compound', 'Compound', 2007,  1200,  '2015-06-01', 1),
    (14, 13,  'al rehab city',               'Compound', 1996, 12000,  '2010-01-01', 1),
    ( 2, 18,  'palm hills new cairo compound', 'Compound', 2008,  3000,  '2014-06-01', 1),
    (17, 18,  'fifth square compound',       'Compound', 2010,  2800,  '2018-01-01', 1),
    (15, 18,  'mivida compound',             'Compound', 2010,  5000,  '2018-06-01', 1),
    (11, 18,  'hyde park new cairo compound', 'Compound', 2010,  5000,  '2020-06-01', 1),
    (16, 18,  'mountain view icity compound', 'Compound', 2014,  4000,  '2022-12-01', 0),
    ( 1, 19,  'bloomfields',                 'Compound', 2018, 10600,  '2026-01-01', 0),
    (29, 19,  'la mirada',                   'Compound', 2019,   608,  '2025-01-01', 0),
    (18, 19,  'sarai',                       'Compound', 2017,  6000,  '2027-01-01', 0),
    (14, 20,  'noor city',                   'Compound', 2017,  8000,  '2025-06-01', 0),
    (28, 20,  'il bosco',                    'Compound', 2019,  3000,  '2024-01-01', 0),
    (22, 25,  'sodic east',                  'Compound', 2016,  2000,  '2023-01-01', 0),
    (22, 25,  'new zayed',                   'Compound', 2021,  1500,  '2026-12-01', 0),
    (21, 25,  'zed west compound',           'Tower',    2016,  1200,  '2023-06-01', 0),
    (22, 25,  'elysium',                     'Compound', 2023,   500,  '2027-01-01', 0),
    (12, 26,  'rock eden',                   'Compound', 2018,   800,  '2024-12-01', 0),
    (10, 26,  'sun capital',                 'Compound', 2017,  4000,  '2025-01-01', 0),
    (22, 28,  'sodic westown compound',      'Compound', 2006,  1500,  '2013-01-01', 1),
    (22, 30,  'beverly hills compound',      'Compound', 2001,  3000,  '2010-01-01', 1),
    ( 7, 31,  'garden hills compound',       'Compound', 2015,  2500,  '2022-01-01', 1),
    ( 1, 44,  'hacienda bay',                'Resort',   2010,  2000,  '2018-01-01', 1),
    (15, 46,  'marassi',                     'Resort',   2008,  5000,  '2022-06-01', 0),
    ( 3, 47,  'amwaj',                       'Resort',   2010,  3000,  '2020-06-01', 1),
    (31, 45,  'marina 1',                    'Resort',   1990,  1500,  '1995-01-01', 1), 
    ( 6, 50,  'new alamein city',            'Tower',    2019,  3000,  '2025-06-01', 0),
    (10, 52,  'telal sokhna',                'Resort',   2015,  1200,  '2022-01-01', 1), 
    (12, 52,  'azha',                        'Resort',   2016,  1800,  '2023-01-01', 0),
    (10, 52,  'the groove',                  'Resort',   2018,  1000,  '2024-01-01', 0), 
    (13, 52,  'la vista gardens',            'Resort',   2008,  1000,  '2015-06-01', 1),
    ( 6, 54,  'al galala city',              'City',     2018,  5000,  '2026-01-01', 0),
    (31, 51,  'porto sokhna',                'Resort',   2001,  3000,  '2015-01-01', 1),
    ( 1, 53,  'il monte galala',             'Resort',   2016,  1500,  '2023-01-01', 0);
GO
 
SELECT 'Cities'        AS [Table], COUNT(*) AS [Rows] FROM Cities        UNION ALL
SELECT 'Neighborhoods',             COUNT(*)           FROM Neighborhoods UNION ALL
SELECT 'Developers',                COUNT(*)           FROM Developers    UNION ALL
SELECT 'Properties',                  COUNT(*)           FROM Properties UNION ALL
SELECT 'Agents',                  COUNT(*)           FROM Agents  UNION ALL
SELECT 'Projects',                  COUNT(*)           FROM Projects;
 
SELECT p.Project_ID, p.Project_Name, d.Developer_Name, n.Neighborhood_Name, c.City_Name
FROM Projects p
JOIN Developers    d ON p.Developer_ID    = d.Developer_ID
JOIN Neighborhoods n ON p.Neighborhood_ID = n.Neighborhood_ID
JOIN Cities        c ON n.City_ID         = c.City_ID
ORDER BY c.City_Name, n.Neighborhood_Name, p.Project_Name;
 
SELECT * FROM Cities;
SELECT * FROM Neighborhoods ORDER BY City_ID, Neighborhood_ID;
SELECT * FROM Developers    ORDER BY City_ID, Developer_ID;
GO

-- Installment due dates must be within plan start and end dates
SELECT pi.Installment_ID, pi.Due_Date, pp.Plan_Start_Date, pp.Plan_End_Date
FROM Payment_Installments pi
JOIN Payment_Plan pp ON pi.Plan_ID = pp.Plan_ID
WHERE pi.Due_Date < pp.Plan_Start_Date OR pi.Due_Date > pp.Plan_End_Date;

 DELETE FROM Payment_Installments;

-- Step 1: Switch away from the database
USE master;

-- Step 2: Force disconnect all other connections
ALTER DATABASE realstate_db SET SINGLE_USER WITH ROLLBACK IMMEDIATE;

-- Step 3: Drop the database
DROP DATABASE IF EXISTS realstate_db;

-- Step 4: Recreate it fresh
CREATE DATABASE realstate_db;

-- Step 5: Switch back to it
USE realstate_db;

USE realstate_db;
GO

-- 1. Reset all to Active first (Optional, to start clean)
UPDATE Properties SET Listing_Status = 'Active';

-- 2. Randomly select 50% of properties and set them to 'Sold'
UPDATE Properties
SET Listing_Status = 'Sold'
WHERE Property_ID IN (
    SELECT TOP (50) PERCENT Property_ID
    FROM Properties
    ORDER BY NEWID()
);
GO
