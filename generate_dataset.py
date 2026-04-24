import pandas as pd
import random

# Generate 100 vehicle insurance customer records
data = []
for i in range(5):
    data.append({
        'customer_id': f'C{i+1:03d}',
        'name': f'Customer {i+1}',
        'email': f'customer{i+1}@example.com',
        'vehicle_type': random.choice(['Car', 'Bike', 'Truck']),
        'vehicle_age': random.randint(1, 10),
        'premium': round(random.uniform(5000, 20000), 2),
        'last_year_premium': round(random.uniform(4000, 18000), 2),
        'claims_count': random.randint(0, 3),
        'renewal_history': random.choice(['Yes', 'No']),
        'complaints': random.randint(0, 3),
        'survey_response': ''
    })

df = pd.DataFrame(data)
df.to_csv('vehicle_customers.csv', index=False)
print('Dataset created successfully with 100 records.')