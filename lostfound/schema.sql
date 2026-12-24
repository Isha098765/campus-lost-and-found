CREATE TABLE IF NOT EXISTS users (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    name          VARCHAR(100) NOT NULL,
    email         VARCHAR(190) NOT NULL UNIQUE,
    phone         VARCHAR(15) NOT NULL,
    password_hash VARCHAR(255) NOT NULL
);

CREATE TABLE IF NOT EXISTS items (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    user_id     INT NOT NULL,
    kind        ENUM('lost', 'found') NOT NULL,
    title       VARCHAR(100) NOT NULL,
    category    VARCHAR(30) NOT NULL,
    colour      VARCHAR(30) NOT NULL,
    place       VARCHAR(50) NOT NULL,
    item_date   DATE NOT NULL,
    description VARCHAR(500) NOT NULL DEFAULT '',
    question    VARCHAR(200),
    status      ENUM('open', 'returned') NOT NULL DEFAULT 'open',
    FOREIGN KEY (user_id) REFERENCES users (id)
);

CREATE TABLE IF NOT EXISTS claims (
    id      INT AUTO_INCREMENT PRIMARY KEY,
    item_id INT NOT NULL,
    user_id INT NOT NULL,
    answer  VARCHAR(300) NOT NULL,
    status  ENUM('pending', 'accepted', 'rejected') NOT NULL DEFAULT 'pending',
    UNIQUE KEY one_claim_per_student (item_id, user_id),
    FOREIGN KEY (item_id) REFERENCES items (id),
    FOREIGN KEY (user_id) REFERENCES users (id)
);
