# Online Restaurant Ordering System (OROS)

ITCS 3155 Group 16. A FastAPI and MySQL backend for menus, inventory, ordering, payments, promotions and reviews.

## Requirements

* Python 3.10 or newer
* MySQL 8 running locally

## Setup

### 1. Install packages

```bash
pip install -r requirements.txt
```

### 2. Create the database

In MySQL:

```sql
CREATE DATABASE oros_db;
```

### 3. Configure the connection

Create a file named `.env` in the project root (it is gitignored, so it is never committed):

```
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=oros_db
```

Optional: `DB_HOST` (default `localhost`) and `DB_PORT` (default `3306`).

### 4. Create the tables

Start the server once; it creates any missing tables on startup:

```bash
uvicorn api.main:app --reload
```

Stop it with `Ctrl+C` before seeding.

### 5. Load sample data

```bash
python seed_menu.py
python seed_orders.py
```

`seed_menu.py` adds categories, menu items, ingredients and recipes. `seed_orders.py` adds sample customers, saved cards and a week of orders. Run them in that order.

## Run the server

```bash
uvicorn api.main:app --reload
```

## Test the API in the built-in docs

[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

## Run the unit tests

```bash
pytest
```

The tests use an in-memory SQLite database, so they do not need MySQL.

## Resetting the database

The server only creates tables that are missing; it does not change existing ones. After pulling changes to the models, rebuild the database:

```sql
DROP DATABASE oros_db;
CREATE DATABASE oros_db;
```

Then repeat steps 4 and 5.

## Final Project Presentation

[Download our Group 16 Final Presentation Video](https://github.com/tpryan22/ITCS3155-finalproject-Group-16/releases/tag/v1.0.0)
