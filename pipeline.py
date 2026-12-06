import pandas as pd
import psycopg
import os
from dotenv import load_dotenv

load_dotenv()
def load_file(path):
    df = pd.read_csv(path)
    print(f'Получено строк : {len(df)}')
    return df
def validate_data(df):
    required_columns = {'client','success','platform','time'}

    missing_columns = required_columns.difference(df.columns)
    if len(missing_columns) > 0:
        raise ValueError(f'Не хватает колонок : {missing_columns}')

    if df[list(required_columns)].isnull().any().any():
        raise ValueError('В обязательных колонках есть пустые значения')

    allowed_platforms = {
        "phone",
        "computer",
        "tablet"
    }

    wrong_platforms = (
            set(df["platform"]) - allowed_platforms
    )

    if wrong_platforms:
        raise ValueError(
            f"Неизвестные платформы: {wrong_platforms}"
        )

def prepare_data(df):

    df['success'] = (
        df['success'].astype(str).str.lower().map({'true': True, 'false': False})
    )
    return df

def make_records(df):
    records = []
    for row in df.itertuples(index=False):

        records.append(
            (
                int(row.client),
                bool(row.success),
                row.platform,
                int(row.time)
            )
        )
        return records


def get_connection():

    connection = psycopg.connect(
        host=os.environ["DB_HOST"],
        port=int(os.environ["DB_PORT"]),
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=int(os.environ["DB_PASSWORD"])
    )

    return connection


def insert_new_rows(connection, records):
    cursor = connection.cursor()

    cursor.execute('''
    CREATE UNIQUE INDEX IF NOT EXISTS logs_unique_event 
    ON logs (client,success,platform,time)
    '''
    )
    cursor.execute('''
    SELECT COUNT(*) FROM logs1''')

    rows_before = cursor.fetchone()[0]

    cursor.executemany(
        """
        INSERT INTO logs (
            client,
            success,
            platform,
            time
        )
        VALUES (%s, %s, %s, %s)
        ON CONFLICT DO NOTHING;
        """,
        records
    )

    connection.commit()

    cursor.execute('''
    SELECT COUNT(*) FROM logs1''')

    rows_after = cursor.fetchone()[0]

    inserted = rows_after - rows_before
    print(f'Добавлено строк:{inserted}')
    print(f'Пропущено уже существующих:{len(records)-inserted}')

    cursor.close()

def run_pipeline():
    df = load_file('logs_new_day.csv')

    validate_data(df)
    df = prepare_data(df)
    records = make_records(df)
    connection = get_connection()
    insert_new_rows(connection, records)
    connection.close()

if __name__ == "__main__":
    run_pipeline()