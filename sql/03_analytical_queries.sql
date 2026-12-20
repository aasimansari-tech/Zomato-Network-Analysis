-- =============================================================================
-- 03_analytical_queries.sql
-- Zomato Restaurant Network Analysis (SQL Server / T-SQL)
-- Phase 3: Global Footprint, Delhi NCR Micro-Market & Operational Profiling
-- =============================================================================

-- 1. Global Footprint & Online Delivery Penetration across 15 Countries
SELECT
    Country_Name,
    COUNT(RestaurantId) AS Restaurant_Count,
    CAST(COUNT(RestaurantId) * 100.0 / SUM(COUNT(RestaurantId)) OVER () AS DECIMAL(5,2)) AS Footprint_Pct,
    SUM(CASE WHEN Has_Online_Delivery = 'Yes' THEN 1 ELSE 0 END) AS Online_Delivery_Count,
    CAST(
        SUM(CASE WHEN Has_Online_Delivery = 'Yes' THEN 1 ELSE 0 END) * 100.0 / COUNT(RestaurantId)
        AS DECIMAL(5,2)
    ) AS Online_Delivery_Pct
FROM dbo.Zomato_Dataset
GROUP BY Country_Name
ORDER BY Restaurant_Count DESC;
GO

-- 2. Micro-Market Analysis (Delhi NCR Hub): Top Dense Localities
SELECT TOP 10
    Location,
    COUNT(RestaurantId) AS Active_Listings,
    CAST(AVG(Rating) AS DECIMAL(3,2)) AS Avg_Rating,
    SUM(CASE WHEN Has_Table_Booking = 'Yes' THEN 1 ELSE 0 END) AS Table_Booking_Count
FROM dbo.Zomato_Dataset
WHERE City IN ('New Delhi', 'Gurgaon', 'Noida', 'Faridabad', 'Ghaziabad')
GROUP BY Location
ORDER BY Active_Listings DESC;
GO

-- 3. Connaught Place Table Booking Rating Premium
SELECT
    Has_Table_Booking,
    COUNT(RestaurantId) AS Venue_Count,
    CAST(AVG(Rating) AS DECIMAL(3,1)) AS Avg_Rating,
    MIN(Rating) AS Min_Rating,
    MAX(Rating) AS Max_Rating,
    CAST(AVG(CAST(Votes AS FLOAT)) AS DECIMAL(8,1)) AS Avg_Votes
FROM dbo.Zomato_Dataset
WHERE Location = 'Connaught Place'
GROUP BY Has_Table_Booking;
GO

-- 4. Analytical Windowing: Rolling Count Across Distinct Markets
SELECT
    RestaurantId,
    Restaurants_name,
    City,
    Location,
    Rating,
    COUNT(RestaurantId) OVER (
        PARTITION BY Location
        ORDER BY RestaurantId
    ) AS Rolling_Count
FROM dbo.Zomato_Dataset
ORDER BY Location, RestaurantId;
GO

-- 5. Operational Profiling: Finding Elite Moderately Priced Venues
SELECT
    RestaurantId,
    Restaurants_name,
    City,
    Location,
    Average_Cost_For_Two,
    Rating,
    Votes,
    Has_Table_Booking,
    Has_Online_Delivery
FROM dbo.Zomato_Dataset
WHERE Average_Cost_For_Two < 1000
  AND Rating > 4
  AND Votes > 4
  AND Has_Table_Booking = 'Yes'
  AND Has_Online_Delivery = 'Yes'
ORDER BY Rating DESC, Votes DESC;
GO
