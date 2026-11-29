# MigraLytics export: three small analyses with the tidyverse.
# Point the paths at your own export files (Settings > Export in the app).
suppressPackageStartupMessages(library(readr))
suppressPackageStartupMessages(library(dplyr))
suppressPackageStartupMessages(library(lubridate))

episodes <- read_csv("migralytics-export-sample.csv", show_col_types = FALSE)
days     <- read_csv("migralytics-daylogs-sample.csv", show_col_types = FALSE)
intakes  <- read_csv("migralytics-intakes-sample.csv", show_col_types = FALSE)

# 1. Migraine and headache days per month
episodes |>
  mutate(month = format(date, "%Y-%m")) |>
  group_by(month, kind) |>
  summarise(days = n_distinct(date), .groups = "drop") |>
  tidyr::pivot_wider(names_from = kind, values_from = days, values_fill = 0) |>
  tail(6)

# 2. Does a short night come before an attack?
days |>
  mutate(sleep_h     = as.numeric(difftime(wakeTime, bedTime, units = "hours")),
         short_night = sleep_h < 6.5,
         attack_next = (date + days(1)) %in% episodes$date) |>
  group_by(short_night) |>
  summarise(rate = mean(attack_next), n = n())

# 3. How well does each medication work?
intakes |>
  count(name, efficacy) |>
  group_by(name) |>
  mutate(share = round(n / sum(n), 2))
