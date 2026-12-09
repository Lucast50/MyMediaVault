ALTER TABLE reviews
    ADD COLUMN user_id INTEGER
    REFERENCES users(id)
    ON DELETE SET NULL;

CREATE INDEX idx_reviews_user_id
    ON reviews(user_id);