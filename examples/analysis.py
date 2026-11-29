# MigraLytics export: three small analyses with pandas.
# Point the paths at your own export files (Settings > Export in the app).
import pandas as pd

episodes = pd.read_csv("migralytics-export-sample.csv",
                       parse_dates=["startTime", "endTime"])
days = pd.read_csv("migralytics-daylogs-sample.csv",
                   parse_dates=["bedTime", "wakeTime"])
intakes = pd.read_csv("migralytics-intakes-sample.csv")

# 1. Migraine and headache days per month
episodes["month"] = episodes["date"].str[:7]
per_month = (episodes.groupby(["month", "kind"])["date"].nunique()
             .unstack(fill_value=0))
print(per_month.tail(6))

# 2. Does a short night come before an attack?
sleep = days["wakeTime"] - days["bedTime"]
days["sleep_h"] = sleep.dt.total_seconds() / 3600
next_day = pd.to_datetime(days["date"]) + pd.Timedelta(days=1)
days["attack_next_day"] = next_day.dt.strftime("%Y-%m-%d").isin(episodes["date"])
days["short_night"] = days["sleep_h"] < 6.5
print(days.groupby("short_night")["attack_next_day"].agg(["mean", "size"]))

# 3. How well does each medication work?
helped = pd.crosstab(intakes["name"], intakes["efficacy"], normalize="index")
print(helped.round(2))
