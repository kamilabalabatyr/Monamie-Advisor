-- MonAmie Smart Beauty Advisor: business questions answered with SQL (SQLite)
-- Each query starts with "-- Q<n>:" followed by the business question; app.py reads this file.

-- Q1: Which sales channel brings the most revenue?
SELECT channel,
       COUNT(*)                 AS orders,
       SUM(total_kzt)           AS revenue_kzt,
       ROUND(AVG(total_kzt))    AS avg_check_kzt
FROM Orders
WHERE status <> 'cancelled'
GROUP BY channel
ORDER BY revenue_kzt DESC;

-- Q2: Do customers buy more often after advice from the AI or from an operator?
SELECT answered_by,
       COUNT(*)                                   AS sessions,
       SUM(purchased)                             AS purchases,
       ROUND(100.0 * SUM(purchased) / COUNT(*), 1) AS conversion_pct,
       ROUND(AVG(rating), 2)                      AS avg_rating
FROM ChatSessions
GROUP BY answered_by;

-- Q3: Which products does the advisor recommend most, and how often are they added to the cart?
SELECT p.name, p.category, p.price_kzt,
       COUNT(*)                                          AS times_recommended,
       SUM(r.added_to_cart)                              AS added_to_cart,
       ROUND(100.0 * SUM(r.added_to_cart) / COUNT(*), 1) AS cart_rate_pct
FROM Recommendations r
JOIN Products p ON p.product_id = r.product_id
GROUP BY p.product_id
ORDER BY times_recommended DESC
LIMIT 10;

-- Q4: Which skin types and concerns do customers have most often?
SELECT skin_type,
       COUNT(*)                                                    AS customers,
       SUM(CASE WHEN concerns LIKE '%acne%'         THEN 1 ELSE 0 END) AS acne,
       SUM(CASE WHEN concerns LIKE '%dryness%'      THEN 1 ELSE 0 END) AS dryness,
       SUM(CASE WHEN concerns LIKE '%pigmentation%' THEN 1 ELSE 0 END) AS pigmentation,
       SUM(CASE WHEN concerns LIKE '%ageing%'       THEN 1 ELSE 0 END) AS ageing,
       SUM(CASE WHEN concerns LIKE '%redness%'      THEN 1 ELSE 0 END) AS redness
FROM SkinProfiles
GROUP BY skin_type
ORDER BY customers DESC;

-- Q5: Why are chats handed over to people, and who handles them?
SELECT reason,
       COUNT(*)                     AS handoffs,
       GROUP_CONCAT(DISTINCT operator) AS operators
FROM Handoffs
GROUP BY reason
ORDER BY handoffs DESC;

-- Q6: What share of customers buy more than once (repeat-customer rate)?
SELECT COUNT(*)                                                AS buying_customers,
       SUM(CASE WHEN n_orders >= 2 THEN 1 ELSE 0 END)           AS repeat_customers,
       ROUND(100.0 * SUM(CASE WHEN n_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*), 1) AS repeat_rate_pct
FROM (SELECT customer_id, COUNT(*) AS n_orders
      FROM Orders WHERE status <> 'cancelled'
      GROUP BY customer_id);

-- Q7: At what hours do customers use the chat (is support needed after 20:00)?
SELECT CAST(strftime('%H', started_at) AS INTEGER) AS hour,
       COUNT(*)                                   AS sessions
FROM ChatSessions
GROUP BY hour
ORDER BY hour;

-- Q8: Which often-recommended products are about to run out (stock-out risk)?
SELECT p.name, p.stock_qty, COUNT(r.rec_id) AS times_recommended
FROM Products p
JOIN Recommendations r ON r.product_id = p.product_id
GROUP BY p.product_id
HAVING p.stock_qty <= 5
ORDER BY times_recommended DESC, p.stock_qty
LIMIT 10;
