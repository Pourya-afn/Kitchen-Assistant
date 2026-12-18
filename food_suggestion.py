import kitchen_db
import db
import pandas as pd
import os


def get_user():
    if os.path.exists("current_session_user.txt"):
        with open("current_session_user.txt", "r") as f:
            data = f.read().strip()
            return data.split(",")[0].strip() if data else None
    return None

def get_kitchen_db():
  username = get_user()
  user_id = db.get_user_id(username)
  rows = kitchen_db.get_inventory(user_id)
  df = pd.DataFrame(rows, columns=["ing_id", "quantity"])

#called by FRONTEND
def suggestion_proccess():
    pass