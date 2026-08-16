# Query 1, What is the overall customer churn rate?
#Answer, The overall customer churn rate is 26.54%. This means about 27 out of every 100 customers have left NexaTel.
SELECT
    COUNT(*) AS total_customers,
    SUM(CASE WHEN churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(
        100.0 * SUM(CASE WHEN churn = 'Yes' THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS churn_rate_percentage
FROM churn_status;

#Query 2, Which contract type has the highest churn rate?
#Answer, That customers which have month- to - month contract , they are more likely to be churned.


SELECT
    a.contract,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN ch.churn = 'Yes' THEN 1 ELSE 0 END)
        AS churned_customers,
    ROUND(
        100.0 * SUM(CASE WHEN ch.churn = 'Yes' THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS churn_rate_percentage
FROM accounts a
JOIN churn_status ch
    ON a.customer_id = ch.customer_id
GROUP BY a.contract
ORDER BY churn_rate_percentage DESC;


#Query3, Which internet service type has the highest churn rate?
#Answer, Fiber optic customers have the highest churn rate. This means they are more likely to leave the company.
SELECT
    s.internet_service,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN ch.churn = 'Yes' THEN 1 ELSE 0 END)
        AS churned_customers,
    ROUND(
        100.0 * SUM(CASE WHEN ch.churn = 'Yes' THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS churn_rate_percentage
FROM services s
JOIN churn_status ch
    ON s.customer_id = ch.customer_id
GROUP BY s.internet_service
ORDER BY churn_rate_percentage DESC;


#Query4, What is the average tenure of churned versus retained customers?
#Answer, The churned customers have a lower average tenure than retained customers. This means customers who stay longer with NexaTel are less likely to churn.

SELECT
    ch.churn,
    COUNT(*) AS customer_count,
    ROUND(AVG(c.tenure), 2) AS average_tenure_months
FROM customers c
JOIN churn_status ch
    ON c.customer_id = ch.customer_id
GROUP BY ch.churn;


#Query5, Do churned customers have higher average monthly charges?
#Answer, Yes, the churned customers have higher average monthly charges than retained customers. This means customers paying more each month are more likely to churn.

SELECT
    ch.churn,
    COUNT(*) AS customer_count,
    ROUND(AVG(a.monthly_charges), 2) AS average_monthly_charges
FROM accounts a
JOIN churn_status ch
    ON a.customer_id = ch.customer_id
GROUP BY ch.churn;

#Query6,Which contract and payment-method combinations have the highest churn rates?
#Answer, The month-to-month contracts with electronic check payments have the highest churn rate. This shows that these customers are more likely to leave the company.

SELECT
    a.contract,
    a.payment_method,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN ch.churn = 'Yes' THEN 1 ELSE 0 END)
        AS churned_customers,
    ROUND(
        100.0 * SUM(CASE WHEN ch.churn = 'Yes' THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS churn_rate_percentage
FROM accounts a
JOIN churn_status ch
    ON a.customer_id = ch.customer_id
GROUP BY
    a.contract,
    a.payment_method
HAVING COUNT(*) >= 50
ORDER BY churn_rate_percentage DESC
LIMIT 5;

#Query7,How much monthly revenue is at risk from customers who have churned?
#Answer, NexaTel has monthly revenue at risk from customers who have churned. This shows that customer churn can cause a significant loss of monthly income.

SELECT
    COUNT(*) AS churned_customers,
    ROUND(SUM(a.monthly_charges), 2) AS monthly_revenue_at_risk
FROM accounts a
JOIN churn_status ch
    ON a.customer_id = ch.customer_id
WHERE ch.churn = 'Yes';

#Query8, What is the churn rate for customers with less than 6 months of tenure and no technical support?
#Answer, The Customers with less than 6 months of tenure and no techinal support , they are more likely to leave the company sooner so they have a high churned rate.

SELECT
    COUNT(*) AS total_customers,
    SUM(CASE WHEN ch.churn = 'Yes' THEN 1 ELSE 0 END)
        AS churned_customers,
    ROUND(
        100.0 * SUM(CASE WHEN ch.churn = 'Yes' THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS churn_rate_percentage
FROM customers c
JOIN services s
    ON c.customer_id = s.customer_id
JOIN churn_status ch
    ON c.customer_id = ch.customer_id
WHERE c.tenure < 6
  AND s.tech_support = 'No';

#Query9, Which gender has the higher churn rate?
#Answer, Almost Both of them are likely to be equally churned , there is not much difference between them.

SELECT
    c.gender,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN ch.churn = 'Yes' THEN 1 ELSE 0 END)
        AS churned_customers,
    ROUND(
        100.0 * SUM(CASE WHEN ch.churn = 'Yes' THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS churn_rate_percentage
FROM customers c
JOIN churn_status ch
    ON c.customer_id = ch.customer_id
GROUP BY c.gender
ORDER BY churn_rate_percentage DESC;

#Query10, Which payment method has the highest churn rate?
#Answer, The Electronic check is the payment method with the highest churn rate. This suggests that customers using electronic check payments are more likely to leave the company,

SELECT
    a.payment_method,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN ch.churn = 'Yes' THEN 1 ELSE 0 END)
        AS churned_customers,
    ROUND(
        100.0 * SUM(CASE WHEN ch.churn = 'Yes' THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS churn_rate_percentage
FROM accounts a
JOIN churn_status ch
    ON a.customer_id = ch.customer_id
GROUP BY a.payment_method
ORDER BY churn_rate_percentage DESC;

#Query11,Do senior citizens have a higher churn rate?
#Answer, Yes, senior citizens have a higher churn rate compared with non-senior customers. This indicates that senior customers may require additional support and targeted retention strategies to reduce churn.

SELECT
    CASE
        WHEN c.senior_citizen = 1 THEN 'Senior Citizen'
        ELSE 'Non-Senior Citizen'
    END AS customer_group,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN ch.churn = 'Yes' THEN 1 ELSE 0 END)
        AS churned_customers,
    ROUND(
        100.0 * SUM(CASE WHEN ch.churn = 'Yes' THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS churn_rate_percentage
FROM customers c
JOIN churn_status ch
    ON c.customer_id = ch.customer_id
GROUP BY c.senior_citizen
ORDER BY churn_rate_percentage DESC;

#Query12, How does churn vary across different tenure groups?
#Answer, Churn is generally higher among customers with shorter tenure and decreases as customer tenure increases. Customers who have been with the company for a shorter period are more likely to churn, while long-term customers tend to be more loyal and have lower churn rates. This suggests that NexaTel should focus more on retaining new customers during their first few months.

SELECT
    CASE
        WHEN c.tenure < 6 THEN '0-5 months'
        WHEN c.tenure < 12 THEN '6-11 months'
        WHEN c.tenure < 24 THEN '12-23 months'
        WHEN c.tenure < 48 THEN '24-47 months'
        ELSE '48+ months'
    END AS tenure_group,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN ch.churn = 'Yes' THEN 1 ELSE 0 END)
        AS churned_customers,
    ROUND(
        100.0 * SUM(CASE WHEN ch.churn = 'Yes' THEN 1 ELSE 0 END)
        / COUNT(*),
        2
    ) AS churn_rate_percentage
FROM customers c
JOIN churn_status ch
    ON c.customer_id = ch.customer_id
GROUP BY tenure_group
ORDER BY churn_rate_percentage DESC;
