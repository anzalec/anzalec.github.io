import pandas as pd
import mysql.connector
import numpy as np

# Read the CSV, skipping the first column
df = pd.read_csv(r'C:\Users\ciann\Desktop\Code\Senior_Design\Data\Website_Figure_Data\average_gait_angle_run_0.csv', usecols=[1, 2], low_memory=False)

# Rename columns to match database schema
new_column_names = {
    'time (s)': 'Time_',
    'angle (deg)': 'Angle'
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
INSERT INTO patient_angle_data 
(patient_id, session_id, session_date, Time_, Angle)
VALUES ('cgrummer', 3000, '2025-04-15 18:46:52', %s, %s)
"""

# Convert DataFrame to list of tuples
values = df[['Time_', 'Angle']].values.tolist()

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
            
        check_query = """
        SELECT COUNT(*) FROM patient_angle_data 
        WHERE patient_id = 'cgrummer' AND session_id = 3000
        """
        
        cursor.execute(check_query)
        exists = cursor.fetchone()[0]
        
        if exists:
            print("Entry already exists. Skipping insertion.")
        else:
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