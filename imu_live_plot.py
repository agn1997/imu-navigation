import pandas as pd
import time
import random
import os

# קובץ היעד
file_path = "IMU_positions_03_08_2025-17_57_44.csv"

# אם הקובץ לא קיים, ניצור אותו עם שורת כותרת
if not os.path.exists(file_path):
    df = pd.DataFrame(columns=['Time from start[s]', 'X[m]', 'Y[m]', 'Z[m]'])
    df.to_csv(file_path, index=False)

# נקודת התחלה (תיזמון ואינקראמנט רנדומלי)
time_counter = 2.0  # נניח שהקובץ שלך מתחיל מ-1.5 שניות
while True:
    # צור נקודה חדשה
    new_row = {
        'Time from start[s]': time_counter,
        'X[m]': random.uniform(-1, 1),
        'Y[m]': random.uniform(-1, 1),
        'Z[m]': random.uniform(-1, 1)
    }

    # כתוב לקובץ
    df = pd.DataFrame([new_row])
    df.to_csv(file_path, mode='a', header=False, index=False)

    print(f"Added row at t={time_counter:.2f}")
    time_counter += 0.5
    time.sleep(1.5)  # המתן לפני שמוסיפים נקודה חדשה