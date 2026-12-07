import psycopg
import os
from dotenv import load_dotenv
load_dotenv()

import pandas as pd
import scipy as sp





connection = psycopg.connect(host=os.environ["DB_HOST"],
        port=int(os.environ["DB_PORT"]),
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=int(os.environ["DB_PASSWORD"])
                             )
print('Подключено')

cursor = connection.cursor()

query = '''
SELECT *
FROM logs1
'''

cursor.execute(query)

rows = cursor.fetchall()
columns = [column.name for column in cursor.description]
df = pd.DataFrame(rows, columns=columns)
print(df.head(4))
print(cursor.description)

df['event_time']=pd.to_datetime(df['time1'], unit='s', utc=True)
print(df.head(4))

summary = (
    df.groupby('platform')
    .agg(
        events=('client','size'),
        unique_clients=('client','nunique'),
        successes = ('success','sum'),
        success_rate=('success','mean')
    )
    .sort_values(by='success_rate', ascending=False)
)
summary['success_rate'] = (summary['success_rate']*100).round(2)
summary = summary.reset_index()
print(summary)

cursor.execute('''
CREATE TABLE summary(
platform VARCHAR(20),
events INTEGER,
unique_clients INTEGER,
successes INTEGER,
success_rate NUMERIC);

''')

records = []

for _, row in summary.iterrows():
    records.append(
        (
            row['platform'],
            int(row['events']),
            int(row['unique_clients']),
            int(row['successes']),
            float(row['success_rate'])

        )
    )
print(records)

cursor.executemany(
    '''
    INSERT INTO summary (platform, events, unique_clients, successes, success_rate)
    VALUES (%s, %s, %s, %s, %s);
    
    ''',
    records
)

cursor.execute('''
CREATE OR REPLACE VIEW logs_analytics AS
SELECT
    client,
    success,
    platform,
    to_timestamp(time1) AS event_time
FROM logs1;''')

connection.commit()

cursor.close()
connection.close()


