USE realstate_db
GO
--------------------------------------------- Market Supply & Inventory Analysis -------------------------------------------------------

				----------- Which cities and neighborhoods have the highest density of listings? ---------------------------

				select c.City_Name , N.Neighborhood_Name , COUNT(P.Property_ID) As Total_Listing
				from Cities C
				join Neighborhoods N ON C.City_ID = N.City_ID
				Left join Properties P ON N.Neighborhood_ID = P.Neighborhood_ID
				Group by C.City_Name , N.Neighborhood_Name
				Order by Total_Listing DESC;

				---- What is the total unit capacity entering the market (Off-Plan) vs. what is currently Ready? -----------

				SELECT P.Completion_Status, Count(P.Property_ID) AS Property_Count 
				FROM Properties P
				GROUP BY Completion_Status
				ORDER BY Completion_Status Desc;

				---- How many days does it take for a property to go from Listing_Date to Transaction_Date? -----------

				SELECT P.Property_Type,AVG(DATEDIFF(DAY, P.Listing_Date, T.Transaction_Date)) AS Avg_Days_To_Close
				FROM Properties P
				JOIN Transactions T ON P.Property_ID = T.Property_ID
				GROUP BY P.Property_Type;

---------------------------------------------  Pricing & Valuation Insights --------------------------------------------------------------

			------------------- How does a property's price compare to its neighborhood average? -----------------

			SELECT P.Property_ID , P.Price_Per_Sqm ,
					N.Avg_Price_Per_Sqm , (P.Price_Per_Sqm - N.Avg_Price_Per_Sqm) As Variance_From_Avg
			From Properties P
			JOIN Neighborhoods N ON P.Neighborhood_ID = N.Neighborhood_ID
			WHERE P.Listing_Status = 'Active' AND P.Listing_Purpose = 'Sale';

			---------------- Which neighborhoods offer the highest theoretical annual rental yield?----------------
/*
			Rental yield analysis --> the process of evaluating the profitability of a rental property by comparing 
			the income generated from rental payments to the property's purchase price or market value
*/ 

			SELECT N.Neighborhood_Name , ROUND(AVG(( P.Monthly_Rent_EGP * 12) / NULLIF(P.Price_EGP , 0)) * 100  , 1) AS Avg_Annual_Profit_PCT
			FROM Properties P
			JOIN Neighborhoods N ON P.Neighborhood_ID = N.Neighborhood_ID
			WHERE P.Listing_Purpose = 'Rent'
			GROUP BY N.Neighborhood_Name
			ORDER BY Avg_Annual_Profit_PCT DESC; 

			----------------- Which bedroom count offers the best "Value for Money" (lowest Price per Sqm) in each city?-------------
			Select C.City_Name , P.Bedrooms,AVG(P.Price_Per_Sqm) AS Avg_Price_Sqm
			from Properties P
			join Cities C On P.City_ID = C.City_ID
			Group by C.City_Name , P.Bedrooms
			Order by C.City_Name , Avg_Price_Sqm Asc;

			----------------- What is the average price difference for apartments with a Pool vs. those without?-------------
			SELECT Property_Type,Has_Pool,AVG(Price_Per_Sqm) AS Avg_Price_Sqm,COUNT(*) AS Unit_Count
			FROM Properties
			WHERE Property_Type IN ('Apartment' , 'Villa')
			GROUP BY Property_Type, Has_Pool;


---------------------------------------------  Sales & Agent Performance -----------------------------------------------------------------

			----------------- Which agents are most successful at closing deals? ----------------------------------------------
/*
			Conversion Rate --> the percentage of an agent's total listings that successfully turned into closed deals (transactions)
*/
			Select A.Full_Name , A.Total_Listings AS Current_Listing ,
				   Count(T.Transaction_ID) AS Closed_Deals,
				   CAST(COUNT(T.Transaction_ID) As float) / NULLIF(A.Total_Listings , 0) * 100 AS Conversion_Rate
			FROM Agents A
			LEFT JOIN Transactions T ON A.Agent_ID = T.Agent_ID
			GROUP BY A.Agent_ID , A.Full_Name , A.Total_Listings
			HAVING COUNT(T.Transaction_ID) <= A.Total_Listings 
			ORDER BY Closed_Deals DESC;

			----------------- Do "Tru_Brokers" or "Quality Listers" close higher-value deals? ------------------------------------

			Select Is_Tru_Broker , Is_Quality_Lister ,
				   AVG(Agreed_Price_EGP) AS Avg_Transaction_Value,
				   COUNT(T.Transaction_ID) AS Total_Sales
			FROM Agents A
			JOIN Transactions T ON A.Agent_ID = T.Agent_ID
			GROUP BY Is_Tru_Broker , Is_Quality_Lister;
			
---------------------------------------------  Buyer Persona & Demand ------------------------------------------------------------------

			----------------- How much more (or less) are buyers paying compared to their maximum budget?--------------------------
			SELECT B.Buyer_ID, B.Budget_Max_EGP, T.Agreed_Price_EGP,
					(T.Agreed_Price_EGP - B.Budget_Max_EGP) AS Budget_Variance
			FROM Buyers B
			JOIN Transactions T ON B.Buyer_ID = T.Buyer_ID;

			----------------- Active buyers nationalities in the market --------------------------
			SELECT B.Nationality,SUM(B.Buyer_ID) AS Total_Buyers
			FROM Buyers B
			Group BY B.Nationality
			ORDER BY Total_Buyers DESC;

			----------------- Which nationalities spend the most on "Apartment"? --------------------------
			SELECT B.Nationality,SUM(T.Agreed_Price_EGP) AS Total_Investment
			FROM Buyers B
			JOIN Transactions T ON B.Buyer_ID = T.Buyer_ID
			JOIN Properties P ON T.Property_ID = P.Property_ID
			WHERE P.Property_Type = 'Apartment'
			GROUP BY B.Nationality
			ORDER BY Total_Investment DESC;

			----------------- Which nationalities spend the most on "Villas"? --------------------------
			SELECT B.Nationality,SUM(T.Agreed_Price_EGP) AS Total_Investment
			FROM Buyers B
			JOIN Transactions T ON B.Buyer_ID = T.Buyer_ID
			JOIN Properties P ON T.Property_ID = P.Property_ID
			WHERE P.Property_Type = 'Villa'
			GROUP BY B.Nationality
			ORDER BY Total_Investment DESC;

			----------------- Which nationalities spend the most on "Studios"? --------------------------
			SELECT B.Nationality,SUM(T.Agreed_Price_EGP) AS Total_Investment
			FROM Buyers B
			JOIN Transactions T ON B.Buyer_ID = T.Buyer_ID
			JOIN Properties P ON T.Property_ID = P.Property_ID
			WHERE P.Property_Type = 'Studio'
			GROUP BY B.Nationality
			ORDER BY Total_Investment DESC;

---------------------------------------------  Financials & Payment Risk ------------------------------------------------------------------

			----------------- What is the total value of "Overdue" payments and their associated late fees?--------------------------
			Select Stat , Count(*) AS Installment_Count,SUM(Amount_Due_EGP) As Total_Due,SUM(Late_Fee_EGP) AS Total_Late_Fees
			FROM Payment_Installments
			Where Stat IN ('Overdue' , 'Pending')
			Group By Stat;

			----------------- What is the expected cash inflow for the next 6 months?------------------------------------------------
			Select FORMAT(Due_Date , 'MM-yyyy')AS Payment_Month, Sum(Amount_Due_EGP) AS Expected_Revenue
			From Payment_Installments
			WHERE Due_Date Between GETDATE() AND DATEADD(MONTH,6,GETDATE()) AND Stat = 'Pending'
			Group By FORMAT(Due_Date , 'MM-yyyy')
			Order by Payment_Month;

			----------------- Which neighborhoods have the highest total value of "Overdue" payments?---------------------------------
			SELECT N.Neighborhood_Name, SUM(PI.Amount_Due_EGP) AS Total_Overdue_Amount, COUNT(PI.Installment_ID) AS Overdue_Count
			FROM Payment_Installments PI
			JOIN Payment_Plan PP ON PI.Plan_ID = PP.Plan_ID
			JOIN Transactions T ON PP.Transaction_ID = T.Transaction_ID
			JOIN Properties P ON T.Property_ID = P.Property_ID
			JOIN Neighborhoods N ON P.Neighborhood_ID = N.Neighborhood_ID
			WHERE PI.Stat = 'Overdue'
			GROUP BY N.Neighborhood_Name
			ORDER BY Total_Overdue_Amount DESC;
			
			