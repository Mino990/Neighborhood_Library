INSERT INTO members (name, email, phone) VALUES
    ('Elina', 'elnaz@el.com', '555-0101'),
    ('Zooni', 'zooni@ni.com', '555-0102'),
    ('Minha', 'minha@or.com', '555-0103')
ON CONFLICT (email) DO NOTHING;

INSERT INTO books (title, author, isbn, total_copies, available_copies) VALUES
    ('Thinking Fast and Slow', 'Daniel Kahneman', '9780374533557', 2, 2),
    ('Clean Code', 'Robert C. Martin','9780132350884', 1, 1),
    ('Limitless Mind', 'Jo Boaler', '9780062851744', 3, 3),
    ('Python Cookbook',   'David Beazley and Brian K. Jones', '9781449340377', 1, 1)
ON CONFLICT (isbn) DO NOTHING;
