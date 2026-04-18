
SELECT 
    p.Property_ID,
    p.Price_EGP,
    p.Price_Per_Sqm,
    p.Completion_Status,
    pr.Project_ID,
    d.Developer_Name,
    d.Total_Projects,
    c.City_Name,
    n.Neighborhood_Name
FROM Properties p
LEFT JOIN Projects pr ON p.Project_ID = pr.Project_ID
LEFT JOIN Developers d ON pr.Developer_ID = d.Developer_ID
LEFT JOIN Cities c ON p.City_ID = c.City_ID
LEFT JOIN Neighborhoods n ON p.Neighborhood_ID = n.Neighborhood_ID;



SELECT 
    p.Property_ID,
    p.Size_Sqm,
    p.Property_Type,
    p.Price_EGP,
    p.Monthly_Rent_EGP,
    t.Agreed_Price_EGP,
    n.Neighborhood_Name,
    n.Avg_Price_Per_Sqm
FROM Properties p
LEFT JOIN Neighborhoods n ON p.Neighborhood_ID = n.Neighborhood_ID
LEFT JOIN Transactions t ON p.Property_ID = t.Property_ID;



SELECT 
    a.Agent_ID,
    a.Years_EXP,
    a.Total_Listings,
    a.Agency_Name,
    t.Transaction_ID,
    t.Commission_EGP,
    t.Agreed_Price_EGP,
  
ABS(DATEDIFF(DAY, p.Listing_Date, t.Transaction_Date)) AS Days_To_Close FROM Transactions t
JOIN Agents a ON t.Agent_ID = a.Agent_ID
JOIN Properties p ON t.Property_ID = p.Property_ID;


SELECT 
    b.Buyer_ID,
    b.Nationality,
    b.Budget_Max_EGP,
    t.Agreed_Price_EGP,
    p.Bedrooms
FROM Buyers b
LEFT JOIN Transactions t ON b.Buyer_ID = t.Buyer_ID
LEFT JOIN Properties p ON t.Property_ID = p.Property_ID;



SELECT 
    pi.Installment_ID,
    pi.Due_Date,
    YEAR(pi.Due_Date) AS Due_Year,
    MONTH(pi.Due_Date) AS Due_Month,
    pi.Amount_Due_EGP,
    pi.Stat,
    pi.Late_Fee_EGP,
    t.Payment_Method,
    t.Agreed_Price_EGP
FROM Payment_Installments pi
JOIN Payment_Plan pp ON pi.Plan_ID = pp.Plan_ID
JOIN Transactions t ON pp.Transaction_ID = t.Transaction_ID;