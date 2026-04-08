import numpy as np
import pandas as pd
import geojson
from geojson import FeatureCollection

class Flight():
    def __init__(self, dep, dest, idx, t_live, t_sim, flight_mode, plane_type, plane_model, 
                 dep_code, dep_name, dep_place, dep_country,
                 dest_code, dest_name, dest_place, dest_country):
        self.lon1 = dep[0]
        self.lat1 = dep[1]
        self.lon2 = dest[0]
        self.lat2 = dest[1]
        self.idx = idx
        self.t_live = t_live
        self.t_sim = t_sim
        self.flight_mode = flight_mode
        self.plane_type = plane_type
        self.plane_model = plane_model
        self.dep_code = dep_code
        self.dep_name = dep_name
        self.dep_place = dep_place
        self.dep_country = dep_country
        self.dest_code = dest_code
        self.dest_name = dest_name
        self.dest_place = dest_place
        self.dest_country = dest_country

    @property
    def __geo_interface__(self):
        return {
            'type': 'Feature',
            'properties': {
                'ID': self.idx,
                'live_time': self.t_live,
                'sim_time': self.t_sim,
                'flight_mode': self.flight_mode,
                'plane_type': self.plane_type,
                'plane_model': self.plane_model,
                'dep_code': self.dep_code,
                'dep_name': self.dep_name,
                'dep_place': self.dep_place,
                'dep_country': self.dep_country,
                'dest_code': self.dest_code,
                'dest_name': self.dest_name,
                'dest_place': self.dest_place,
                'dest_country': self.dest_country
            },
            'geometry': {
                'type': 'LineString',
                'coordinates': [
                    [self.lon1, self.lat1],
                    [self.lon2, self.lat2]
                ]
            }
        }
        
        
csv_file = 'csv/flightlog.csv'
geojson_file = 'geojson/flights.geojson'
flights = pd.read_csv(csv_file, sep=';', encoding='UTF-8')

# Filters
filters = True
#filter1 = flights['flight_mode'] == 'asobo-freeflights'
#filter2 = flights['plane_model'] == 'baron'



filtered = flights[
        (flights['dep_name'] != 'UNK') &
        (flights['dest_name'] != 'UNK') &
        filters
    ]



cols = [
    'dep_lon', 'dep_lat', 'dep_alt',
    'dest_lon', 'dest_lat', 'dest_alt'
]

for col in cols:
    filtered[col] = pd.to_numeric(filtered[col], errors='coerce')

filtered = filtered.fillna(0)

flights_geo = []
for i in range(len(filtered)):
    flight_geo = Flight((filtered.iloc[i]['dep_lon'], filtered.iloc[i]['dep_lat']), 
                        (filtered.iloc[i]['dest_lon'], filtered.iloc[i]['dest_lat']), 
                        str(filtered.iloc[i]['flight_idx']), filtered.iloc[i]['timest_utc'], filtered.iloc[i]['sim_time'],
                        filtered.iloc[i]['flight_mode'], filtered.iloc[i]['plane_type'], filtered.iloc[i]['plane_model'],
                        filtered.iloc[i]['dep_code'], filtered.iloc[i]['dep_name'], filtered.iloc[i]['dep_place'], filtered.iloc[i]['dep_countr'],
                        filtered.iloc[i]['dest_code'], filtered.iloc[i]['dest_name'], filtered.iloc[i]['dest_place'], filtered.iloc[i]['dest_countr'])
    flights_geo.append(flight_geo)        
        
flights_geo_collection = FeatureCollection(flights_geo) 
flights_collection_geojson = geojson.dumps(flights_geo_collection)

with open (geojson_file, "w", encoding="UTF8") as w:
    w.write(flights_collection_geojson)