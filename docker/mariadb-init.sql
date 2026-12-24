-- Allow the application user to create/drop the temporary Django test database.
GRANT ALL PRIVILEGES ON *.* TO 'news_user'@'%' WITH GRANT OPTION;
FLUSH PRIVILEGES;
