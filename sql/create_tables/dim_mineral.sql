CREATE TABLE IF NOT EXISTS analytics.dim_mineral(
    mineral_id INT PRIMARY KEY,
    mineral_title TEXT NOT NULL UNIQUE
    );