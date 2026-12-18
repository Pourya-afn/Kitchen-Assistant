import os
import sqlite3


def get_db_path(username):
    """ساخت مسیر فایل دیتابیس اختصاصی برای هر کاربر"""
    return f"inventory_{username}.db"


def init_db(username):
    print("in init db")
    """ساخت جدول یخچال برای کاربر خاص در صورت عدم وجود"""
    db_path = get_db_path(username)
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS inventory (
                ing_id INTEGER PRIMARY KEY,
                quantity REAL NOT NULL
            )
        """)
        conn.commit()
    except sqlite3.Error as e:
        print(f"خطا در ایجاد پایگاه داده محلی برای {username}: {e}")
    finally:
        if conn is not None:
            conn.close()


def add_item(username, ing_id, quantity):
    """اضافه کردن یا افزایش مقدار ماده اولیه در یخچال کاربر"""
    db_path = get_db_path(username)
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO inventory (ing_id, quantity) 
            VALUES (?, ?)
            ON CONFLICT(ing_id) DO UPDATE SET quantity = quantity + ?
        """, (ing_id, quantity, quantity))
        conn.commit()
    except sqlite3.Error as e:
        print(f"خطا در ثبت اطلاعات در دیتابیس محلی: {e}")
    finally:
        if conn is not None:
            conn.close()


def get_inventory(username):
    """گرفتن لیست تمام مواد داخل یخچال کاربر"""
    db_path = get_db_path(username)
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT ing_id, quantity FROM inventory")
        rows = cursor.fetchall()
        return rows
    except sqlite3.Error as e:
        print(f"خطا در خواندن اطلاعات از دیتابیس محلی: {e}")
        return []
    finally:
        if conn is not None:
            conn.close()


def delete_local_db(username):
    """حذف فایل دیتابیس محلی کاربر (بعد از سینک موفق)"""
    db_path = get_db_path(username)
    if os.path.exists(db_path):
        try:
            os.remove(db_path)
        except OSError as e:
            print(f"خطا در حذف دیتابیس محلی {username}: {e}")


def delete_item(username, ing_id, quantity):
    """کاهش مقدار یک ماده اولیه در یخچال محلی و حذف ردیف در صورت رسیدن به صفر یا کمتر"""
    db_path = get_db_path(username)
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE inventory SET quantity = quantity - ? WHERE ing_id = ?",
            (quantity, ing_id),
        )
        cursor.execute(
            "DELETE FROM inventory WHERE ing_id = ? AND quantity <= 0", (ing_id,)
        )
        conn.commit()
    except sqlite3.Error as e:
        print(f"خطا در کاهش یا حذف اطلاعات از دیتابیس محلی: {e}")
    finally:
        if conn is not None:
            conn.close()


def load_local_database(username, items):
    """ریختن لیست اقلام [(ing_id, quantity), ...] در دیتابیس محلی کاربر"""
    db_path = get_db_path(username)
    if not items:
        return True
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.executemany(
            """
                INSERT INTO inventory (ing_id, quantity)
                VALUES (?, ?)
                ON CONFLICT(ing_id) DO UPDATE SET quantity = excluded.quantity
            """,
            items,
        )
        conn.commit()
        return True
    except sqlite3.Error as e:
        print(f"خطا در پر کردن دیتابیس محلی برای {username}: {e}")
        return False
    finally:
        if conn is not None:
            conn.close()