-- =============================================================================
-- 01_schema_and_cleaning.sql
-- Zomato Restaurant Network Analysis (SQL Server / T-SQL)
-- Phase 1: Schema Validation, Primary Key Foundation & Structural Cleansing
-- =============================================================================

-- 1. Create normalized Country Reference Table
IF OBJECT_ID('dbo.Country_Reference', 'U') IS NOT NULL
    DROP TABLE dbo.Country_Reference;
GO

CREATE TABLE dbo.Country_Reference (
    CountryCode INT PRIMARY KEY,
    Country_Name NVARCHAR(100) NOT NULL
);
GO

-- 2. Create Staging & Clean Core Restaurant Table
IF OBJECT_ID('dbo.Zomato_Dataset', 'U') IS NOT NULL
    DROP TABLE dbo.Zomato_Dataset;
GO

CREATE TABLE dbo.Zomato_Dataset (
    RestaurantId          INT           NOT NULL,
    Restaurants_name      NVARCHAR(255) NOT NULL,
    CountryCode           INT           NOT NULL,
    Country_Name          NVARCHAR(100) NULL,
    City                  NVARCHAR(120) NOT NULL,
    Location              NVARCHAR(255) NOT NULL,
    Cuisines              NVARCHAR(500) NOT NULL,
    Average_Cost_For_Two  DECIMAL(12,2) NOT NULL,
    Currency              NVARCHAR(60)  NOT NULL,
    Has_Table_Booking     VARCHAR(5)    NOT NULL CHECK (Has_Table_Booking IN ('Yes', 'No')),
    Has_Online_Delivery   VARCHAR(5)    NOT NULL CHECK (Has_Online_Delivery IN ('Yes', 'No')),
    Is_Delivering_Now     VARCHAR(5)    NOT NULL CHECK (Is_Delivering_Now IN ('Yes', 'No')),
    Price_Range           TINYINT       NOT NULL CHECK (Price_Range BETWEEN 1 AND 4),
    Rating                DECIMAL(3,1)  NOT NULL CHECK (Rating BETWEEN 0.0 AND 5.0),
    Votes                 INT           NOT NULL CHECK (Votes >= 0),
    CONSTRAINT PK_Zomato_Restaurant PRIMARY KEY (RestaurantId),
    CONSTRAINT FK_Zomato_Country FOREIGN KEY (CountryCode)
        REFERENCES dbo.Country_Reference(CountryCode)
);
GO

-- 3. Deduplication Pass: Isolate and remove redundant RestaurantId records
WITH RankedRestaurants AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY RestaurantId
            ORDER BY Votes DESC, Rating DESC
        ) AS rn
    FROM dbo.Zomato_Staging_Raw
)
DELETE FROM RankedRestaurants
WHERE rn > 1;
GO

-- 4. Purge Low-Signal Attributes (e.g., Switch_to_order_menu, Address_Raw, Rating_Color_Hex)
-- In production staging, dropping unused columns lowers memory allocation
-- and accelerates downstream analytical scans.
IF COL_LENGTH('dbo.Zomato_Dataset', 'Switch_to_order_menu') IS NOT NULL
    ALTER TABLE dbo.Zomato_Dataset DROP COLUMN Switch_to_order_menu;
GO
