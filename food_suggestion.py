import kitchen_db
import db
import pandas as pd
import os


def get_user():
    from  structure import _current_user
    username = _current_user
    return username

def get_kitchen_db():
  username = get_user()
  rows = kitchen_db.get_inventory(username)
  df = pd.DataFrame(rows, columns=["ing_id", "quantity"])

#called by FRONTEND
def suggestion_proccess():
    pass