import pandas as pd
import mysql.connector
import numpy as np

# Read the CSV with low_memory=False
df = pd.read_csv(r'C:\Users\ciann\Desktop\TestDataCgrummer.csv', low_memory=False)

# Rename columns to match database schema
new_column_names = {
    'cgrummer': 'patient_id',
    '0': 'time',
    '0.1': 'acc_1_x',
    '0.2': 'acc_1_y',
    '0.3': 'acc_1_z',
    '0.4': 'gyro_1_x',
    '0.5': 'gyro_1_y',
    '0.6': 'gyro_1_z',
    '0.7': 'emg_1_value',
    '0.8': 'acc_2_x',
    '0.9': 'acc_2_y',
    '0.10': 'acc_2_z',
    '0.11': 'gyro_2_x',
    '0.12': 'gyro_2_y',
    '0.13': 'gyro_2_z',
    '0.14': 'emg_2_value',
    '0.15': 'emg_3_value'
}
df = df.rename(columns=new_column_names)

# Make sure all rows have 'cgrummer' as patient_id
df['patient_id'] = 'cgrummer'

# Print data info before cleaning
print("Data types before cleaning:")
print(df.dtypes)
print("\nAny NaN values?")
print(df.isna().sum())

# Replace NaN values with 0
df = df.fillna(0)

# Convert all numeric columns to float
numeric_columns = df.columns.drop('patient_id')
df[numeric_columns] = df[numeric_columns].astype(float)

# Additional cleaning: replace any remaining NaN or inf values with 0
df = df.replace([np.inf, -np.inf], 0)
df = df.fillna(0)

# Connect to RDS
conn = mysql.connector.connect(
    host="patientdata.cbg8ucgomro2.us-east-2.rds.amazonaws.com",
    user="admin",
    password="SmartStride!",
    database="patient_data"
)

cursor = conn.cursor()

# Prepare the insert statement
insert_query = """
INSERT INTO patient_session_data 
(patient_id, time, acc_1_x, acc_1_y, acc_1_z, gyro_1_x, gyro_1_y, gyro_1_z,
emg_1_value, acc_2_x, acc_2_y, acc_2_z, gyro_2_x, gyro_2_y, gyro_2_z,
emg_2_value, emg_3_value)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

# Convert DataFrame to list of tuples
values = df.values.tolist()

try:
    # Insert in smaller batches
    batch_size = 1000
    for i in range(0, len(values), batch_size):
        batch = values[i:i + batch_size]
        # Additional validation of batch data
        clean_batch = []
        for row in batch:
            clean_row = [
                str(val) if isinstance(val, str) else 
                0.0 if np.isnan(val) or np.isinf(val) else 
                float(val) 
                for val in row
            ]
            clean_batch.append(clean_row)
            
        cursor.executemany(insert_query, clean_batch)
        conn.commit()
        print(f"Inserted rows {i} to {min(i + batch_size, len(values))}")

except Exception as e:
    print(f"\nError occurred: {str(e)}")
    print("Error type:", type(e))
    # Print the problematic batch if there's an error
    if 'batch' in locals():
        print("Last batch that caused error:")
        for row in batch[:5]:  # Print first 5 rows of the problematic batch
            print(row)
finally:
    cursor.close()
    conn.close()