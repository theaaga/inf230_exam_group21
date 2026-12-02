from pathlib import Path
import csv
import sqlite3
import sys

DB_PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("WorksheetD_group8_Database.db")
DATA_DIR = Path(__file__).resolve().parent / "data"

LOAD_PLAN = [
    ("Researcher", "researcher.csv", ["researcher_id", "researcher_name"]),
    ("SimulationSoftware", "simulation_software.csv", ["software_id", "software_name", "software_version"]),
    ("WeatherData", "weather_data.csv", ["weather_id", "weather_location"]),
    ("BuildingModel", "building_model.csv", ["model_id", "model_version"]),
    ("ParameterSet", "parameter_set.csv", ["parameter_set_id", "parameter_set_name"]),
    ("SimulationParameter", "simulation_parameter.csv",
     ["parameter_id", "parameter_set_id", "parameter_name", "parameter_value", "parameter_unit"]),
    ("SimulationRun", "simulation_run.csv",
     ["run_id", "execution_time", "researcher_id", "software_id", "weather_id", "model_id", "parameter_set_id"]),
    ("ReproductionRun", "reproduction_run.csv", ["run_id", "reproduces_run_id"]),
    ("EnergyResult", "energy_result.csv", ["result_id", "run_id", "energy_value", "energy_unit"]),
]

CLEAR_ORDER = [
    "EnergyResult",
    "ReproductionRun",
    "SimulationParameter",
    "SimulationRun",
    "ParameterSet",
    "BuildingModel",
    "WeatherData",
    "SimulationSoftware",
    "Researcher",
]

def read_csv(filename, columns):
    path = DATA_DIR / filename
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != columns:
            raise ValueError(
                f"{filename}: expected columns {columns}, but found {reader.fieldnames}"
            )
        return [[row[column] for column in columns] for row in reader]

def main():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found: {DB_PATH}\n"
            "Create the tables first using the Worksheet D.2 CREATE TABLE script."
        )

    connection = sqlite3.connect(DB_PATH)
    try:
        connection.execute("PRAGMA foreign_keys = ON;")

        with connection:
            for table in CLEAR_ORDER:
                connection.execute(f"DELETE FROM {table};")

            for table, filename, columns in LOAD_PLAN:
                rows = read_csv(filename, columns)
                placeholders = ", ".join("?" for _ in columns)
                column_list = ", ".join(columns)
                sql = f"INSERT INTO {table} ({column_list}) VALUES ({placeholders});"
                connection.executemany(sql, rows)
                print(f"Loaded {len(rows)} row(s) into {table}")

        print("\nCSV import completed successfully.")
    finally:
        connection.close()

if __name__ == "__main__":
    main()
