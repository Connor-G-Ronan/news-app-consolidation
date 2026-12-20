# News Application Design

## Functional Requirements
- Users register as Reader or Journalist. Editors are created by admin/shell.
- Roles: Reader, Editor, Journalist with group permissions.
- Readers view approved articles and newsletters; subscribe to publishers/journalists.
- Journalists create, view, edit, delete their own articles and newsletters.
- Editors view, approve, update, delete articles/newsletters for their publishers.
- Approval emails subscribers and POSTs to `/api/approved/`.
- REST API exposes articles, subscriptions, newsletters, publishers, users.

## Non-Functional Requirements
- Secure password hashing and validation.
- Token-based API authentication (DRF TokenAuth).
- Environment-based secrets and database credentials.
- PEP 8 compliance and docstrings.
- Automated unit tests.
- MariaDB/MySQL support with SQLite fallback for local testing.

## Normalised Database Tables (3NF)
| Table | Key Fields | Relationships |
|---|---|---|
| customuser | id, username, password, email, role | M2M publishers, M2M journalists |
| publisher | id, name, description | M2M editors, M2M journalists |
| article | id, title, content, approved, notified, created_at | FK author, FK publisher |
| newsletter | id, title, description, created_at | FK author, M2M articles |
| subscription_publishers | user_id, publisher_id | M2M table |
| subscription_journalists | user_id, journalist_id | M2M table |
| approved_article_log | id, title, logged_at | FK article |

All tables are normalised (3NF): no repeating groups, no partial dependencies,
and all non-key attributes depend only on the primary key.

## UI Planning
- Base layout: navigation bar with role-based links.
- Home: approved articles, newsletters, pending articles for editors.
- Article form: title, content, publisher (journalists only).
- Newsletter form: title, description, multi-select articles.
- Subscribe page: checkboxes for publishers and journalists.
- Register/Login: simple form layout.
