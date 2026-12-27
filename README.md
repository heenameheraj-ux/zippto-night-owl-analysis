# zippto-night-owl-analysis
India AI Open, Round 2, Data Analyst (Build)
# Zippto Night Owl: should night delivery continue?

India AI Open, Round 2, Data Analyst (Build). By Heena Meheraj.

## Links
- Report with CFO memo:https://drive.google.com/file/d/1qfswnA7s6bVuQjr3dlgdhTrj1FOxbtx5/view?usp=sharing
- Live dashboard: https://zippto-night-owl-507.streamlit.app
- Notebook: 01_cleaning.ipynb

## Summary
- Night orders earn Rs 48.71 before the fixed store cost, but lose Rs 21.52 per order after it. Day orders earn Rs 97.17.
- A night store needs about 47 orders a night to break even. The average is 32.7, and none of the 16 night stores reaches it.
- Gurugram and Hyderabad account for 84% of the night loss. Bengaluru is almost at break-even.
- Free delivery raised night orders by 14.85%, but cut margin per user from Rs 40.30 to Rs 27.82, and the lift fades over the weeks.
- Recommendation: keep Bengaluru, review Mumbai, pause or shrink Gurugram and Hyderabad, and do not roll out free delivery.

## Files
| File | What it is |
|---|---|
| 01_cleaning.ipynb | Cleaning, the 12 questions, margin, experiment and bonus analyses |
| app.py, requirements.txt | Streamlit dashboard |
| answer_table.csv | Answers to the questions, with how each was calculated |
| cleaning_log.csv | Row counts for each cleaning step |
| dashboard_fact.csv | Aggregated table that feeds the dashboard |
| breakeven_by_city.csv, breakeven_by_store.csv | Orders needed per store-night to cover the night store cost |
| experiment_weekly.csv, experiment_lift_by_week.csv | Free delivery experiment by week |
| repeat_by_city_group.csv | Night repeat customers by city and experiment group |
| night_demand_forecast.csv, forecast_backtest.csv | Bonus: 4-week night forecast and its backtest |
| bonus_day_orders_summary.csv | Bonus: day orders of night users |

## How to run
- Notebook: open 01_cleaning.ipynb in Google Colab, download the dataset from the task page, and choose Runtime, then Run all.
- Dashboard: pip install -r requirements.txt, then streamlit run app.py.