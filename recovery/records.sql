CREATE TABLE pr95_records (
  id CHAR(32) CHARACTER SET ascii COLLATE ascii_bin PRIMARY KEY,
  owner CHAR(26) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  created DATETIME NOT NULL,
  title VARCHAR(500) NOT NULL,
  idea TEXT NOT NULL,
  mac CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  INDEX by_owner (owner,created,id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
