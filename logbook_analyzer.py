import struct
import re
from datetime import datetime
from datetime import UTC
import numpy as np
import pandas as pd
import codecs

# binary logbook file
binfile = "logbooks/kh_logbook_260407_SR96"

# CSV file to export to
outfile = "csv/flightlog.csv"

# Load airports collection as Pandas DataFrame, serving as lookup table
airports = pd.read_csv("airports.csv", encoding='utf8')
airports = airports.set_index("ident")

# Convert to Hexdump to facilitate searching for signature sequence in order to 
# split the logbook file into individual flight logs
def file_to_hex_stream(path, chunk_size=8192):
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            yield chunk.hex()


# Splits the logbook into individual flight logs and returns them as list 
def split_logbook(path):
    hex_string = "".join(file_to_hex_stream(path))

    with open(path, "rb") as f:
        binstream = f.read()

    # Searching the signature pattern for splitting the logbook
    pattern = r"(?:5f|6[0-9])00000000(?!00)[0-9a-f]{2}000000"
    res = re.search(pattern, hex_string)
    indices = []
    for match in re.finditer(pattern, hex_string):
        indices.append(match.start())
        
    indices = np.array(indices, int)
    ind_offset = indices - 54
    ind_offset_byte = np.zeros(len(indices), int)
    ind_offset_byte = ind_offset // 2
    
    flights_bin = []
    for i in range(0, len(ind_offset_byte)-1):
        flights_bin.append(binstream[ind_offset_byte[i]:ind_offset_byte[i+1]])
    flights_bin.append(binstream[ind_offset_byte[-1]:])
    
    return flights_bin


# Main function, takes a single flight log as binary and an index, returning a Pandas Series object
def analyze_flight(flight_bin_stream, flight_idx):
    # Analyze live timestamp - unix epoch time, 32-b int, byte 24-28
    timest_unix = struct.unpack("<I", flight_bin_stream[24:28])[0]
    timest_utc = datetime.fromtimestamp(timest_unix, UTC).strftime('%Y-%m-%d %H:%M:%S')

    # Analyze flight mode, variable sequence of ASCII chars, starting at byte 38
    flight_mode_sequence = struct.unpack('<64c', flight_bin_stream[36:100])
    char_seq = []
    for byte in flight_mode_sequence:
        # Sequence is terminated by b'\x00'
        if (byte != b'\x00'):
            char = byte.decode('ASCII')
            char_seq.append(char)
        else:
            break
            
    flight_mode = "".join(char_seq)
    offset = 36 + len(char_seq) + 1

    # Sim time is encoded in 6 short ints following the flight mode char sequence
    sim_time_t = struct.unpack('<6H', flight_bin_stream[offset:offset+12])
    sim_time = datetime(*sim_time_t).strftime('%Y-%m-%d %H:%M:%S')

    # Departure airport, encoded in ASCII, 24 bytes after flight mode termination
    # The following 64 bytes contain both departure and destination airport, 
    # with the last airport stated being the destination (if there is one)
    airports_bytes = struct.unpack('<64c', flight_bin_stream[offset+24:offset+88])

    airports_seq = []
    for byte in airports_bytes:
        try:
            char = byte.decode("ASCII")
            airports_seq.append(char)
        except:
            continue
    
    airports_str = "".join(airports_seq)

    pattern = r'[0-9A-Z]{3,4}'
    m = re.findall(pattern, airports_str)
    dep_code = m[0]
    dest_code = m[-1]

    dep_name = ""
    dep_place = ""
    dep_countr = ""
    dep_lat = 0.
    dep_lon = 0.
    dep_alt = 0.
    
    try:
        dep_name = airports.loc[dep_code]['name']
        dep_place = airports.loc[dep_code]['municipality']
        dep_countr = airports.loc[dep_code]['iso_country']
        dep_lat = airports.loc[dep_code]['latitude_deg']
        dep_lon = airports.loc[dep_code]['longitude_deg']
        dep_alt = airports.loc[dep_code]['elevation_ft']
    except:
        dep_name = 'UNK'
        dep_place = 'UNK'
        dep_countr = 'UNK'
        dep_lat = np.nan
        dep_lon = np.nan
        dep_alt = np.nan

    dest_name = ""
    dest_place = ""
    dest_countr = ""
    dest_lat = 0.
    dest_lon = 0.
    dest_alt = 0.

    try:
        dest_name = airports.loc[dest_code]['name']
        dest_place = airports.loc[dest_code]['municipality']
        dest_countr = airports.loc[dest_code]['iso_country']
        dest_lat = airports.loc[dest_code]['latitude_deg']
        dest_lon = airports.loc[dest_code]['longitude_deg']
        dest_alt = airports.loc[dest_code]['elevation_ft']
    except:
        dest_name = 'UNK'
        dest_place = 'UNK'
        dest_countr = 'UNK'
        dest_lat = np.nan
        dest_lon = np.nan
        dest_alt = np.nan

        
    # Plane type and model are given in bytes 176-272
    plane_raw = struct.unpack('<96c', flight_bin_stream[176:272])

    plane_chars = []
    for byte in plane_raw:
        try:
            char = byte.decode("ASCII")
            plane_chars.append(char)
        except:
            continue

    plane_seq = "".join(plane_chars)
    pattern_plane_type = r'(PLANETYPE_)([A-Z]+)'
    m = re.search(pattern_plane_type, plane_seq)
    try:
        plane_type = m.group(2)
    except:
        plane_type = 'UNK'
    
    pattern_plane_model = r'(asobo-aircraft-)([0-9a-u\s]+)'
    m2 = re.search(pattern_plane_model, plane_seq)
    try:
        plane_model = m2.group(2)
    except:
        plane_model = 'UNK'

    flight = pd.Series([flight_idx, timest_utc, sim_time, flight_mode, plane_type, plane_model, dep_code, dep_name, dep_place,
                       dep_countr, dep_lat, dep_lon, dep_alt, dest_code, dest_name, dest_place, dest_countr, dest_lat, dest_lon, dest_alt], 
                       index=['flight_idx', 'timest_utc', 'sim_time', 'flight_mode', 'plane_type', 'plane_model', 'dep_code', 'dep_name', 'dep_place',
                       'dep_countr', 'dep_lat', 'dep_lon', 'dep_alt', 'dest_code', 'dest_name', 'dest_place', 'dest_countr', 'dest_lat', 'dest_lon', 'dest_alt'])
    
    return flight


flights_bin = split_logbook(binfile)

flights = pd.DataFrame(columns=['flight_idx', 'timest_utc', 'sim_time', 'flight_mode', 'plane_type', 'plane_model', 'dep_code', 'dep_name', 'dep_place',
                       'dep_countr', 'dep_lat', 'dep_lon', 'dep_alt', 'dest_code', 'dest_name', 'dest_place', 'dest_countr', 'dest_lat', 'dest_lon', 'dest_alt'])

flights = flights.set_index('flight_idx')

for i in range(len(flights_bin)):
    flight_series = analyze_flight(flights_bin[i], i+1)
    flights = pd.concat(
        [flights, flight_series.to_frame().T])
    
flights.to_csv(outfile, sep=';', encoding='utf8')

