-- =============================================================================
-- 02_geo_normalization.sql
-- Zomato Restaurant Network Analysis (SQL Server / T-SQL)
-- Phase 2: Relational Consolidation & Geo-Normalization
-- =============================================================================

-- 1. Primary-to-Foreign Key Join: Populate explicit Country_Name attribute
UPDATE z
SET z.Country_Name = c.Country_Name
FROM dbo.Zomato_Dataset AS z
INNER JOIN dbo.Country_Reference AS c
    ON z.CountryCode = c.CountryCode;
GO

-- 2. City Name Text-Cleaning Sweep: Fix misspellings & encoding artifacts
-- Prevents fragmentation in downstream GROUP BY & micro-market aggregations
UPDATE dbo.Zomato_Dataset
SET City = CASE
    WHEN TRIM(City) IN ('New Dehli', 'New Dlehi', 'NewDelhi') THEN 'New Delhi'
    WHEN TRIM(City) IN ('Gurgaon', 'Gurgon', 'Gurugram')       THEN 'Gurgaon'
    WHEN TRIM(City) IN ('Kolkatta', 'Calcutta')                THEN 'Kolkata'
    WHEN TRIM(City) IN ('Banglore', 'Bengalooru')              THEN 'Bangalore'
    WHEN TRIM(City) IN ('Mumbay', 'Bombay')                    THEN 'Mumbai'
    WHEN TRIM(City) LIKE 'S%o Paulo'                           THEN 'Sao Paulo'
    WHEN TRIM(City) LIKE '%stanbul'                            THEN 'Istanbul'
    ELSE TRIM(City)
END;
GO

-- 3. Trim Locality / Location whitespace
UPDATE dbo.Zomato_Dataset
SET Location = TRIM(Location),
    Restaurants_name = TRIM(Restaurants_name);
GO
