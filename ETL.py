
import pandas as pd
import sqlite3
import requests

# Define file paths and API
CSV_FILE_PATH = r"C:\Users\Salma\venv\nyc_311_requests.csv"
API_URL = "https://data.cityofnewyork.us/resource/erm2-nwe9.json?$select=unique_key," \
"created_date,agency,complaint_type,descriptor,status,borough,latitude,longitude&$limit=240&$offset=700&$order=created_date DESC"
NEW_DB_PATH = "C:/sqlite/nyc_service_requests_etl.db"
TABLE_NAME = "nyc_service_requests"


def extract_csv(file_path):
    try:
        df = pd.read_csv(file_path)
        df.columns = df.columns.str.lower().str.strip().str.replace(" ", "_")
        print("CSV Data Extracted Successfully")
        return df

    except Exception as e:
        print(f"Error reading CSV file: {e}")
        return pd.DataFrame()


def extract_api(api_url):
    try:
        response = requests.get(api_url, timeout=10)
        response.raise_for_status()

        api_df = pd.DataFrame(response.json())
        api_df.columns = api_df.columns.str.lower().str.strip().str.replace(" ", "_")

        print("API Data Extracted Successfully")
        return api_df

    except Exception as e:
        print(f"Warning: Could not fetch API data - {e}")
        return pd.DataFrame()


def merge_and_clean_data(csv_df, api_df):
    try:
        merged_df = pd.concat([csv_df, api_df], ignore_index=True)

        merged_df = merged_df.dropna(how="all")
        merged_df = merged_df.drop_duplicates(subset=["unique_key"])

        merged_df["created_date"] = pd.to_datetime(
            merged_df["created_date"], errors="coerce"
        ).astype(str)

        merged_df["created_date"] = merged_df["created_date"].replace("NaT", "Unknown")

        merged_df.fillna({
            "agency": "Unknown",
            "complaint_type": "Unknown",
            "descriptor": "Unknown",
            "status": "Unknown",
            "borough": "Unknown",
            "latitude": 0,
            "longitude": 0
        }, inplace=True)

        merged_df["latitude"] = pd.to_numeric(
            merged_df["latitude"], errors="coerce"
        ).fillna(0)

        merged_df["longitude"] = pd.to_numeric(
            merged_df["longitude"], errors="coerce"
        ).fillna(0)

        print("Data Merged and Cleaned Successfully")
        return merged_df

    except Exception as e:
        print(f"Error merging and cleaning data: {e}")
        return pd.DataFrame()

def load_to_sqlite(df, db_path):
    try:
        conn = sqlite3.connect(db_path)
        df.to_sql(TABLE_NAME, conn, if_exists="replace", index=False)
        conn.close()

        print("Data Loaded to SQLite Successfully")

    except Exception as e:
        print(f"Error loading data to SQLite: {e}")


def main():
    print("Starting ETL process...")

    csv_data = extract_csv(CSV_FILE_PATH)
    api_data = extract_api(API_URL)
    merged_cleaned_data = merge_and_clean_data(csv_data, api_data)
    merged_cleaned_data.to_csv("nyc_311_cleaned_final_etl.csv", index=False)
    load_to_sqlite(merged_cleaned_data, NEW_DB_PATH)
    print("ETL Process Completed!")


if __name__ == "__main__":
    main()